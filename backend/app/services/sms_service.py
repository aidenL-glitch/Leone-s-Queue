from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import Customer

try:
    from twilio.rest import Client
except Exception:  # pragma: no cover
    Client = None


def _client():
    if not (settings.twilio_account_sid and settings.twilio_auth_token and Client):
        return None
    return Client(settings.twilio_account_sid, settings.twilio_auth_token)


def can_send_sms(customer: Customer) -> bool:
    return not customer.sms_opted_out


def send_sms(customer: Customer, body: str):
    if not can_send_sms(customer):
        return
    client = _client()
    if client:
        client.messages.create(to=customer.phone, from_=settings.twilio_from_number, body=body)


def handle_inbound_keyword(db: Session, from_number: str, body: str):
    customer = db.query(Customer).filter(Customer.phone == from_number).first()
    if not customer:
        return
    keyword = body.strip().upper()
    if keyword == 'STOP':
        customer.sms_opted_out = True
    elif keyword == 'START':
        customer.sms_opted_out = False
    db.commit()
