import enum
from datetime import datetime, time

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Role(str, enum.Enum):
    admin = 'admin'
    barber = 'barber'


class QueueStatus(str, enum.Enum):
    waiting = 'waiting'
    ready = 'ready'
    in_service = 'in_service'
    complete = 'complete'
    no_show = 'no_show'
    cancelled = 'cancelled'


class AppointmentStatus(str, enum.Enum):
    scheduled = 'scheduled'
    in_service = 'in_service'
    complete = 'complete'
    no_show = 'no_show'
    cancelled = 'cancelled'


class FeeStatus(str, enum.Enum):
    owed = 'owed'
    waived = 'waived'
    paid = 'paid'


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    username: Mapped[str] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(Enum(Role))


class Barber(Base):
    __tablename__ = 'barbers'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    paused_walkins: Mapped[bool] = mapped_column(Boolean, default=False)


class ShopSettings(Base):
    __tablename__ = 'shop_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    default_service_minutes: Mapped[int] = mapped_column(Integer, default=40)
    cushion_minutes: Mapped[int] = mapped_column(Integer, default=10)
    grace_period_minutes: Mapped[int] = mapped_column(Integer, default=10)
    no_show_fee_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=15)
    accepting_walkins: Mapped[bool] = mapped_column(Boolean, default=True)
    public_queue_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_block_booking_for_unpaid_fees: Mapped[bool] = mapped_column(Boolean, default=True)
    workday_start: Mapped[time] = mapped_column(Time, default=time(9, 0))
    workday_end: Mapped[time] = mapped_column(Time, default=time(18, 0))


class Customer(Base):
    __tablename__ = 'customers'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(40), index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    sms_opted_out: Mapped[bool] = mapped_column(Boolean, default=False)
    fee_owed: Mapped[bool] = mapped_column(Boolean, default=False)


class QueueEntry(Base):
    __tablename__ = 'queue_entries'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey('customers.id'))
    barber_id: Mapped[int | None] = mapped_column(ForeignKey('barbers.id'), nullable=True)
    service_type: Mapped[str] = mapped_column(String(120), default='haircut')
    estimated_start_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    estimated_wait_minutes: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[QueueStatus] = mapped_column(Enum(QueueStatus), default=QueueStatus.waiting)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    customer = relationship('Customer')
    barber = relationship('Barber')


class Appointment(Base):
    __tablename__ = 'appointments'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    external_id: Mapped[str | None] = mapped_column(String(120), nullable=True, unique=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey('customers.id'))
    barber_id: Mapped[int] = mapped_column(ForeignKey('barbers.id'))
    start_time: Mapped[datetime] = mapped_column(DateTime)
    duration_minutes: Mapped[int] = mapped_column(Integer)
    status: Mapped[AppointmentStatus] = mapped_column(Enum(AppointmentStatus), default=AppointmentStatus.scheduled)


class BarberBlockType(str, enum.Enum):
    working = 'working'
    break_block = 'break'


class BarberBlock(Base):
    __tablename__ = 'barber_blocks'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    barber_id: Mapped[int] = mapped_column(ForeignKey('barbers.id'))
    block_type: Mapped[BarberBlockType] = mapped_column(Enum(BarberBlockType))
    start_time: Mapped[datetime] = mapped_column(DateTime)
    end_time: Mapped[datetime] = mapped_column(DateTime)


class FeeRecord(Base):
    __tablename__ = 'fee_records'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey('customers.id'))
    appointment_id: Mapped[int] = mapped_column(ForeignKey('appointments.id'))
    amount: Mapped[float] = mapped_column(Numeric(10, 2))
    status: Mapped[FeeStatus] = mapped_column(Enum(FeeStatus), default=FeeStatus.owed)
    auto_charge_attempted: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ServiceDuration(Base):
    __tablename__ = 'service_durations'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_type: Mapped[str] = mapped_column(String(120), unique=True)
    minutes: Mapped[int] = mapped_column(Integer)
