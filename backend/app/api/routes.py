from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, WebSocket
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.entities import (
    Appointment,
    AppointmentStatus,
    Barber,
    BarberBlock,
    Customer,
    FeeRecord,
    FeeStatus,
    QueueEntry,
    QueueStatus,
    Role,
    ShopSettings,
    User,
)
from app.schemas.common import AppointmentCreate, BlockCreate, FeeAction, LoginRequest, QueueJoinRequest, QueueStatusUpdate, SettingsUpdate, Token
from app.services.eta_service import recalculate_walkin_etas
from app.services.fee_service import apply_no_show_fees
from app.services.sms_service import handle_inbound_keyword, send_sms
from app.websockets.manager import ws_manager

router = APIRouter()


@router.post('/auth/login', response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail='Invalid credentials')
    return Token(access_token=create_access_token(user.username))


@router.get('/settings')
def get_settings(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(ShopSettings).first()


@router.patch('/settings')
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db), _=Depends(require_roles(Role.admin))):
    settings_row = db.query(ShopSettings).first()
    for k, v in payload.model_dump(exclude_none=True).items():
        setattr(settings_row, k, v)
    db.commit()
    recalculate_walkin_etas(db)
    return settings_row


@router.post('/walkins/join')
def join_walkin(payload: QueueJoinRequest, db: Session = Depends(get_db)):
    shop_settings = db.query(ShopSettings).first()
    if not shop_settings.accepting_walkins:
        raise HTTPException(status_code=400, detail='Shop is not accepting walk-ins')
    customer = db.query(Customer).filter(Customer.phone == payload.phone).first()
    if not customer:
        customer = Customer(name=payload.name, phone=payload.phone, notes=payload.notes)
        db.add(customer)
        db.flush()
    entry = QueueEntry(customer_id=customer.id, barber_id=payload.barber_id, service_type=payload.service_type, status=QueueStatus.waiting)
    db.add(entry)
    db.commit()
    recalculate_walkin_etas(db)
    db.refresh(entry)
    send_sms(customer, f'You joined the queue. Current ETA: {entry.estimated_wait_minutes} minutes.')
    return {'queue_entry_id': entry.id, 'eta_minutes': entry.estimated_wait_minutes}


@router.get('/queue/live')
def queue_live(db: Session = Depends(get_db), user: User | None = Depends(get_current_user)):
    _ = user
    queue = db.query(QueueEntry).filter(QueueEntry.status.in_([QueueStatus.waiting, QueueStatus.ready, QueueStatus.in_service])).order_by(QueueEntry.created_at).all()
    results = []
    for idx, q in enumerate(queue, 1):
        customer_name = q.customer.name if hasattr(q, 'customer') else ''
        anon = f"{customer_name.split(' ')[0]} {customer_name.split(' ')[-1][:1]}." if customer_name else f'Customer #{q.id}'
        results.append({
            'id': q.id,
            'position': idx,
            'status': q.status,
            'eta_minutes': q.estimated_wait_minutes,
            'barber': q.barber.name if q.barber else None,
            'display_name': anon,
        })
    return {'items': results}


@router.get('/public/queue')
def public_queue(db: Session = Depends(get_db)):
    s = db.query(ShopSettings).first()
    if not s.public_queue_enabled:
        raise HTTPException(status_code=404, detail='Public queue disabled')
    queue = db.query(QueueEntry).filter(QueueEntry.status.in_([QueueStatus.waiting, QueueStatus.ready, QueueStatus.in_service])).order_by(QueueEntry.created_at).all()
    return {
        'accepting_walkins': s.accepting_walkins,
        'items': [
            {
                'position': i + 1,
                'status': q.status,
                'eta_minutes': q.estimated_wait_minutes,
                'barber': q.barber.name if q.barber else None,
                'display_name': f'Customer #{q.id}',
            }
            for i, q in enumerate(queue)
        ],
    }


@router.patch('/queue/{entry_id}/status')
async def update_queue_status(entry_id: int, payload: QueueStatusUpdate, db: Session = Depends(get_db), _=Depends(require_roles(Role.admin, Role.barber))):
    entry = db.query(QueueEntry).filter(QueueEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail='Queue entry not found')
    entry.status = QueueStatus(payload.status)
    db.commit()
    if entry.status == QueueStatus.ready:
        send_sms(entry.customer, 'Your spot is ready. Please come in now.')
    if entry.status == QueueStatus.complete:
        send_sms(entry.customer, f'Thanks for visiting! Leave a review: {settings.review_link}')
    recalculate_walkin_etas(db)
    await ws_manager.broadcast({'type': 'queue_update'})
    return {'ok': True}


@router.post('/appointments')
def create_appointment(payload: AppointmentCreate, db: Session = Depends(get_db), _=Depends(require_roles(Role.admin, Role.barber))):
    customer = db.query(Customer).filter(Customer.phone == payload.phone).first()
    if not customer:
        customer = Customer(name=payload.customer_name, phone=payload.phone)
        db.add(customer)
        db.flush()
    appt = Appointment(
        external_id=payload.external_id,
        customer_id=customer.id,
        barber_id=payload.barber_id,
        start_time=payload.start_time,
        duration_minutes=payload.duration_minutes,
        status=AppointmentStatus.scheduled,
    )
    db.add(appt)
    db.commit()
    recalculate_walkin_etas(db)
    return appt


@router.get('/appointments')
def list_appointments(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return db.query(Appointment).order_by(Appointment.start_time).all()


@router.post('/barber-blocks')
def create_barber_block(payload: BlockCreate, db: Session = Depends(get_db), _=Depends(require_roles(Role.admin, Role.barber))):
    block = BarberBlock(**payload.model_dump())
    db.add(block)
    db.commit()
    recalculate_walkin_etas(db)
    return block


@router.patch('/barbers/{barber_id}/pause')
def pause_barber(barber_id: int, paused: bool, db: Session = Depends(get_db), _=Depends(require_roles(Role.admin, Role.barber))):
    barber = db.query(Barber).filter(Barber.id == barber_id).first()
    barber.paused_walkins = paused
    db.commit()
    recalculate_walkin_etas(db)
    return barber


@router.get('/fees')
def list_fees(db: Session = Depends(get_db), _=Depends(require_roles(Role.admin, Role.barber))):
    apply_no_show_fees(db)
    return db.query(FeeRecord).order_by(FeeRecord.created_at.desc()).all()


@router.patch('/fees/{fee_id}')
def fee_action(fee_id: int, payload: FeeAction, db: Session = Depends(get_db), _=Depends(require_roles(Role.admin))):
    fee = db.query(FeeRecord).filter(FeeRecord.id == fee_id).first()
    if payload.action == 'waive':
        fee.status = FeeStatus.waived
    elif payload.action == 'mark_paid':
        fee.status = FeeStatus.paid
    fee.notes = payload.notes
    customer = db.query(Customer).filter(Customer.id == fee.customer_id).first()
    if customer and fee.status != FeeStatus.owed:
        customer.fee_owed = False
    db.commit()
    return fee


def _validate_webhook_secret(secret: str | None):
    if secret != settings.webhook_secret:
        raise HTTPException(status_code=401, detail='Invalid webhook secret')


@router.post('/webhooks/ghl/appointment-created')
def ghl_appt_created(payload: AppointmentCreate, x_webhook_secret: str | None = Header(default=None), db: Session = Depends(get_db)):
    _validate_webhook_secret(x_webhook_secret)
    return create_appointment(payload, db)


@router.post('/webhooks/ghl/appointment-updated')
def ghl_appt_updated(payload: AppointmentCreate, x_webhook_secret: str | None = Header(default=None), db: Session = Depends(get_db)):
    _validate_webhook_secret(x_webhook_secret)
    appt = db.query(Appointment).filter(Appointment.external_id == payload.external_id).first()
    if not appt:
        return create_appointment(payload, db)
    appt.start_time = payload.start_time
    appt.duration_minutes = payload.duration_minutes
    appt.barber_id = payload.barber_id
    db.commit()
    recalculate_walkin_etas(db)
    return appt


@router.post('/webhooks/ghl/appointment-cancelled')
def ghl_appt_cancelled(external_id: str, x_webhook_secret: str | None = Header(default=None), db: Session = Depends(get_db)):
    _validate_webhook_secret(x_webhook_secret)
    appt = db.query(Appointment).filter(Appointment.external_id == external_id).first()
    if appt:
        appt.status = AppointmentStatus.cancelled
        db.commit()
    return {'ok': True}


@router.post('/webhooks/ghl/contact-joined-walkin')
def ghl_join_walkin(payload: QueueJoinRequest, x_webhook_secret: str | None = Header(default=None), db: Session = Depends(get_db)):
    _validate_webhook_secret(x_webhook_secret)
    return join_walkin(payload, db)


@router.post('/webhooks/sms/inbound')
def inbound_sms(from_number: str, body: str, db: Session = Depends(get_db)):
    handle_inbound_keyword(db, from_number=from_number, body=body)
    return {'ok': True}


@router.websocket('/ws/queue')
async def queue_socket(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except Exception:
        ws_manager.disconnect(websocket)
