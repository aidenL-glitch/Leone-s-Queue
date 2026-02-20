from datetime import datetime, timedelta

from app.services.eta_service import next_available_time


class Obj:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows

    def filter(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def all(self):
        return self.rows


class FakeDB:
    def __init__(self, appointments, blocks):
        self.appointments = appointments
        self.blocks = blocks

    def query(self, model):
        if model.__name__ == 'Appointment':
            return FakeQuery(self.appointments)
        return FakeQuery(self.blocks)


def test_next_available_skips_appointment_and_break():
    now = datetime(2024, 1, 1, 10, 0)
    appointments = [Obj(start_time=now, duration_minutes=30)]
    blocks = [Obj(start_time=now + timedelta(minutes=30), end_time=now + timedelta(minutes=45))]
    db = FakeDB(appointments, blocks)
    barber = Obj(id=1)
    assert next_available_time(db, barber, now) == now + timedelta(minutes=45)


def test_next_available_no_conflict():
    now = datetime(2024, 1, 1, 10, 0)
    db = FakeDB([], [])
    barber = Obj(id=1)
    assert next_available_time(db, barber, now) == now
