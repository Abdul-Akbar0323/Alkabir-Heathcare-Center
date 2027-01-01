"""Add sample records for the current week so the overview is not empty.

Dry run:  python scripts/add_january_samples.py
Write:    python scripts/add_january_samples.py --apply

Records cannot be deleted afterwards. Fees are 0, so money totals do not change.
"""
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app import create_app
from app.models import *
from app import services as s
from app.dashboard import ZONE


def utc(day, hour, minute=0):
    local = datetime.combine(day, time(hour, minute), ZONE)
    return local.astimezone(timezone.utc).replace(tzinfo=None)


def main(apply):
    today = localday()
    sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    mark = f'SAMPLE-{sunday:%Y%m%d}'
    url = db.engine.url
    print(f'Database: {url.database} on {url.host or "local file"}')
    print(f'Week: {sunday} to {sunday + timedelta(days=6)}')
    if db.session.scalar(select(Patient.id).where(Patient.mrn.like(mark + '%')).limit(1)):
        return print('Samples for this week already exist. Nothing added.')
    actor = db.session.scalar(select(UserAccount.id).where(UserAccount.active == True).limit(1))
    doctor = db.session.scalar(select(Doctor).where(Doctor.active == True).limit(1))
    test = db.session.scalar(select(LabTest).where(LabTest.active == True).limit(1))
    if not actor or not doctor:
        return print('Need at least one active user and doctor.')
    if not apply:
        return print('Dry run: would add 4 patients, 10 appointments, visits up to now'
                     + (' and 2 lab orders' if test else '') + '. Use --apply to write.')

    patients = [Patient(mrn=f'{mark}-{i}', full_name=f'Sample Patient {i}',
                        gender=['Female', 'Male'][i % 2], registration_date=utcnow())
                for i in range(1, 5)]
    db.session.add_all(patients)
    db.session.flush()

    visits, n = [], 0
    for offset, count in enumerate([1, 2, 1, 2, 1, 2, 1]):  # Sun..Sat
        day = sunday + timedelta(days=offset)
        for k in range(count):
            patient = patients[n % 4]
            n += 1
            # Early slot, moved later if the doctor is already booked.
            for step in range(20):
                start = utc(day, 8) + timedelta(minutes=30 * (step + k))
                try:
                    booking = s.book(dict(patient_id=patient.id, doctor_id=doctor.id,
                                          scheduled_start=start,
                                          scheduled_end=start + timedelta(minutes=30),
                                          appointment_type='Consultation',
                                          reason='Sample record'), actor)
                    break
                except s.RuleError:
                    continue
            else:
                raise s.RuleError(f'No free slot on {day}.')
            if start <= utcnow():  # never create a visit in the future
                visits.append(s.visit(dict(patient_id=patient.id, doctor_id=doctor.id,
                                           appointment_id=booking.id, visit_date=start,
                                           consultation_fee=0,
                                           symptoms='Sample record'), actor))
    if test:
        for v in visits[-2:]:
            s.order(LabOrder, dict(visit_id=v.id, lab_test_id=test.id,
                                   charged_fee=0, request_date=utcnow()), actor)
    db.session.commit()
    print(f'Added 4 patients, {n} appointments, {len(visits)} visits, '
          f'{min(2, len(visits)) if test else 0} lab orders.')


if __name__ == '__main__':
    with create_app().app_context():
        main('--apply' in sys.argv)