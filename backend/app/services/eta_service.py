from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.entities import Appointment, AppointmentStatus, Barber, BarberBlock, QueueEntry, QueueStatus, ServiceDuration, ShopSettings


def service_minutes(db: Session, service_type: str, settings: ShopSettings) -> int:
    override = db.query(ServiceDuration).filter(ServiceDuration.service_type == service_type).first()
    return (override.minutes if override else settings.default_service_minutes) + settings.cushion_minutes


def next_available_time(db: Session, barber: Barber, start: datetime) -> datetime:
    pointer = start
    appointments = db.query(Appointment).filter(
        Appointment.barber_id == barber.id,
        Appointment.status.in_([AppointmentStatus.scheduled, AppointmentStatus.in_service]),
        Appointment.start_time >= start - timedelta(hours=1),
    ).order_by(Appointment.start_time).all()
    blocks = db.query(BarberBlock).filter(
        BarberBlock.barber_id == barber.id,
        BarberBlock.start_time <= start + timedelta(days=1),
        BarberBlock.end_time >= start,
    ).all()

    for appt in appointments:
        appt_end = appt.start_time + timedelta(minutes=appt.duration_minutes)
        if appt.start_time <= pointer < appt_end:
            pointer = appt_end
        elif pointer <= appt.start_time:
            break

    changed = True
    while changed:
        changed = False
        for block in blocks:
            if block.start_time <= pointer < block.end_time:
                pointer = block.end_time
                changed = True
    return pointer


def recalculate_walkin_etas(db: Session):
    settings = db.query(ShopSettings).first()
    if not settings:
        return
    now = datetime.utcnow()
    waiting = db.query(QueueEntry).filter(QueueEntry.status.in_([QueueStatus.waiting, QueueStatus.ready])).order_by(QueueEntry.created_at).all()
    barbers = db.query(Barber).all()
    barber_pointer = {b.id: next_available_time(db, b, now) for b in barbers if not b.paused_walkins}
    for entry in waiting:
        if entry.barber_id and entry.barber_id in barber_pointer:
            chosen_id = entry.barber_id
        else:
            if not barber_pointer:
                continue
            chosen_id = min(barber_pointer, key=barber_pointer.get)
            entry.barber_id = chosen_id
        start_time = barber_pointer[chosen_id]
        mins = service_minutes(db, entry.service_type, settings)
        entry.estimated_start_at = start_time
        entry.estimated_wait_minutes = max(0, int((start_time - now).total_seconds() // 60))
        barber_pointer[chosen_id] = start_time + timedelta(minutes=mins)
    db.commit()
