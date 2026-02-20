from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.entities import Appointment, AppointmentStatus, Customer, FeeRecord, FeeStatus, ShopSettings
from app.services.sms_service import send_sms


def apply_no_show_fees(db: Session):
    settings = db.query(ShopSettings).first()
    if not settings:
        return
    threshold = datetime.utcnow() - timedelta(minutes=settings.grace_period_minutes)
    missed = db.query(Appointment).filter(
        Appointment.status == AppointmentStatus.scheduled,
        Appointment.start_time < threshold,
    ).all()
    for appt in missed:
        appt.status = AppointmentStatus.no_show
        existing = db.query(FeeRecord).filter(FeeRecord.appointment_id == appt.id).first()
        if existing:
            continue
        fee = FeeRecord(customer_id=appt.customer_id, appointment_id=appt.id, amount=settings.no_show_fee_amount, status=FeeStatus.owed)
        db.add(fee)
        customer = db.query(Customer).filter(Customer.id == appt.customer_id).first()
        if customer:
            customer.fee_owed = True
            send_sms(customer, f'Missed appointment fee of ${settings.no_show_fee_amount} has been applied.')
    db.commit()
