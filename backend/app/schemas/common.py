from datetime import datetime
from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'


class LoginRequest(BaseModel):
    username: str
    password: str


class QueueJoinRequest(BaseModel):
    name: str
    phone: str
    notes: str | None = None
    service_type: str = 'haircut'
    barber_id: int | None = None


class QueueStatusUpdate(BaseModel):
    status: str


class AppointmentCreate(BaseModel):
    external_id: str | None = None
    customer_name: str
    phone: str
    barber_id: int
    start_time: datetime
    duration_minutes: int = 40


class BlockCreate(BaseModel):
    barber_id: int
    block_type: str
    start_time: datetime
    end_time: datetime


class SettingsUpdate(BaseModel):
    default_service_minutes: int | None = None
    cushion_minutes: int | None = None
    grace_period_minutes: int | None = None
    no_show_fee_amount: float | None = None
    accepting_walkins: bool | None = None
    public_queue_enabled: bool | None = None
    auto_block_booking_for_unpaid_fees: bool | None = None


class FeeAction(BaseModel):
    action: str
    notes: str | None = None
