
import os
from datetime import date, datetime, timedelta
from decimal import Decimal

import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy import select, text
from werkzeug.security import generate_password_hash

from .models import *
from .catalog import ROLES
from . import services as s


@click.command('seed')
@with_appcontext
def seed_command():
    # Never allow seeding outside the isolated demo deployment.
    if not current_app.config.get('DEMO_MODE'):
        raise click.ClickException(
            'Seeding is allowed only when DEMO_MODE=1.'
        )

    # Verify the actual connected database, not just the connection URL.
    database = db.session.execute(
        text('SELECT DATABASE()')
    ).scalar_one()

    if database != 'alkabir_demo':
        raise click.ClickException(
            'Wrong database. Seeding is allowed only in alkabir_demo.'
        )

    # Never overwrite or duplicate existing accounts.
    if db.session.scalar(select(UserAccount.id).limit(1)):
        click.echo(
            'Seed skipped: accounts already exist. Nothing deleted.'
        )
        return

    password = os.getenv('DEMO_PASSWORD', '')

    if len(password) < 12:
        raise click.ClickException(
            'Set DEMO_PASSWORD with at least 12 characters.'
        )

    try:
        seed(password)
        click.echo(
            'Synthetic demo data created successfully. Username: demo.'
        )
    except Exception:
        db.session.rollback()
        raise


def _seed(password):
    today = localday()
    now = datetime.combine(today, datetime.min.time())

    # Create application roles.
    roles = [Role(name=name) for name in ROLES]
    db.session.add_all(roles)
    db.session.flush()

    demo_role = next(
        (role for role in roles if role.name == 'Demo Viewer'),
        None
    )

    if demo_role is None:
        raise RuntimeError(
            'Demo Viewer role is missing from app/catalog.py.'
        )

    # Create exactly one demonstration employee.
    employee = Employee(
        employee_number='DEMO-EMP-001',
        full_name='Demo Viewer',
        job_title='Demo Viewer',
        department='Demonstration',
        email='demo@example.com',
        phone='SYNTHETIC-DEMO',
        hire_date=today,
        employment_type='Demonstration',
        base_monthly_salary=0
    )

    db.session.add(employee)
    db.session.flush()

    # Create exactly one public demo login.
    demo_user = UserAccount(
        employee_id=employee.id,
        username='demo',
        password_hash=generate_password_hash(password),
        roles=[demo_role],
        password_changed_at=utcnow()
    )

    db.session.add(demo_user)
    db.session.flush()

    actor = demo_user.id

    # --------------------------------------------------
    # SYNTHETIC PATIENTS
    # --------------------------------------------------

    patients = [
        Patient(
            mrn=f'DEMO-MRN-{i:04}',
            full_name=f'Synthetic Patient {i+1:02}',
            date_of_birth=date(
                1970 + i % 30,
                1 + i % 12,
                1 + i % 27
            ),
            gender=['Female', 'Male'][i % 2],
            phone=f'SYNTHETIC-P-{i:04}',
            email=f'patient{i}@example.com',
            address='Fictional address'
        )
        for i in range(40)
    ]

    # --------------------------------------------------
    # SYNTHETIC DOCTORS
    # --------------------------------------------------

    doctors = [
        Doctor(
            full_name=f'Dr Demo {i+1}',
            specialty=[
                'General medicine',
                'Internal medicine',
                'Paediatrics',
                'Radiology',
                'Family medicine',
                'General medicine'
            ][i],
            qualification='Synthetic MBBS',
            registration_number=f'DEMO-REG-{i}',
            consultation_fee=1000 + i * 200,
            room_number=str(101 + i)
        )
        for i in range(6)
    ]

    db.session.add_all(patients + doctors)
    db.session.flush()

    visits = []

    # --------------------------------------------------
    # SYNTHETIC APPOINTMENTS AND VISITS
    # --------------------------------------------------

    for i in range(50):
        start = now + timedelta(
            days=i // 10 - 2,
            hours=4 + i % 10
        )

        appointment = s.book(
            dict(
                patient_id=patients[i % 40].id,
                doctor_id=doctors[i % 6].id,
                scheduled_start=start,
                scheduled_end=start + timedelta(minutes=30),
                appointment_type='Consultation',
                reason='Synthetic follow-up'
            ),
            actor
        )

        if i < 30:
            visits.append(
                s.visit(
                    dict(
                        patient_id=appointment.patient_id,
                        doctor_id=appointment.doctor_id,
                        appointment_id=appointment.id,
                        symptoms='Demonstration symptoms'
                    ),
                    actor
                )
            )

        elif i < 34:
            appointment.status = 'cancelled'
            appointment.cancellation_reason = (
                'Synthetic scheduling change'
            )

        elif i < 38:
            appointment.status = 'checked_in'
            appointment.check_in_time = utcnow()

    # Additional synthetic walk-in visits.
    for i in range(5):
        visits.append(
            s.visit(
                dict(
                    patient_id=patients[30 + i].id,
                    doctor_id=doctors[i].id,
                    symptoms='Synthetic walk-in'
                ),
                actor
            )
        )

    # --------------------------------------------------
    # SYNTHETIC PHARMACY INVENTORY
    # --------------------------------------------------

    batches = []

    mednames = [
        'Paracetamol', 'Amoxicillin', 'Cetirizine',
        'Omeprazole', 'Metformin', 'Amlodipine',
        'Losartan', 'Ibuprofen', 'Azithromycin',
        'Salbutamol', 'ORS', 'Ferrous sulfate',
        'Folic acid', 'Calcium', 'Vitamin D',
        'Loratadine', 'Pantoprazole', 'Montelukast',
        'Atorvastatin', 'Clopidogrel', 'Aspirin',
        'Zinc', 'Doxycycline', 'Cefixime',
        'Dextromethorphan'
    ]

    for i, name in enumerate(mednames):
        medicine = Medicine(
            generic_name=name,
            brand_name='Demo ' + name,
            strength='Demo pack',
            dosage_form='Tablet',
            stock_unit='unit',
            manufacturer='Fictional Pharma',
            selling_price=Decimal(10 + i * 5),
            reorder_level=20,
            prescription_required=True
        )

        db.session.add(medicine)
        db.session.flush()

        for j in range(2):
            batch = MedicineBatch(
                medicine_id=medicine.id,
                batch_number=f'DEMO-{i}-{j}',
                manufacturing_date=today - timedelta(days=180),
                expiry_date=today + timedelta(
                    days=-10 if i == 0 and j == 0
                    else 30 + j * 300 + i
                ),
                received_date=today,
                supplier_name='Fictional supply co'
            )

            db.session.add(batch)
            db.session.flush()

            s.adjust(
                batch.id,
                10 if i % 8 == 0 else 100,
                'Synthetic opening receipt',
                actor,
                5
            )

            batches.append(batch)

    # Synthetic pharmacy sales.
    for i in range(12):
        s.post_sale(
            [dict(batch_id=batches[2 + i * 2].id, quantity=2)],
            patients[i].id,
            f'seed-sale-{i}',
            actor
        )

    s.adjust(
        batches[3].id,
        -1,
        'Synthetic damaged unit',
        actor
    )

    # --------------------------------------------------
    # SYNTHETIC LABORATORY DATA
    # --------------------------------------------------

    lab_names = [
        'Complete blood count',
        'Blood glucose',
        'Creatinine',
        'Liver enzymes',
        'Lipid profile',
        'Thyroid screen',
        'Urinalysis',
        'CRP',
        'HbA1c',
        'Electrolytes'
    ]

    for i, name in enumerate(lab_names):
        test = LabTest(
            test_code=f'DEMO-T{i}',
            test_name=name,
            specimen_requirement='Blood',
            sample_volume='3 mL',
            container_type='Appropriate tube',
            testing_method='Demonstration',
            expected_turnaround_time='24 hours',
            standard_fee=500 + i * 100
        )

        db.session.add(test)
        db.session.flush()

        params = []

        for j in range(2):
            parameter = LabTestParameter(
                lab_test_id=test.id,
                parameter_name=(
                    ['Haemoglobin', 'White cell count'][j]
                    if i == 0
                    else f'{name} parameter {j+1}'
                ),
                unit='demo units',
                display_order=j
            )

            db.session.add(parameter)
            params.append(parameter)

        db.session.flush()

        order = s.order(
            LabOrder,
            dict(
                visit_id=visits[i].id,
                lab_test_id=test.id,
                assigned_technician=actor
            ),
            actor
        )

        # Synthetic rejected specimen.
        db.session.add(
            Specimen(
                lab_order_id=order.id,
                barcode=f'DEMO-REJECT-{i}',
                status='rejected',
                rejection_reason='Synthetic insufficient volume',
                collected_at=utcnow(),
                collected_by=actor,
                received_at=utcnow(),
                received_by=actor
            )
        )

        # Synthetic accepted specimen.
        specimen = Specimen(
            lab_order_id=order.id,
            barcode=f'DEMO-SP-{i}',
            status='accepted',
            specimen_type='Blood',
            collected_at=utcnow(),
            collected_by=actor,
            received_at=utcnow(),
            received_by=actor
        )

        db.session.add(specimen)
        db.session.flush()

        report = s.new_report(
            LabReport,
            order.id,
            actor
        )

        report.result_summary = 'Synthetic demonstration results'

        for parameter in params:
            s.result(
                dict(
                    report_id=report.id,
                    parameter_id=parameter.id,
                    specimen_id=specimen.id,
                    numeric_result=Decimal('12.5'),
                    unit=parameter.unit,
                    reference_range='Demo range 10-15'
                ),
                actor
            )

        if i % 4:
            s.report_transition(
                LabReport,
                report.id,
                'verify',
                actor
            )

        if i % 4 in [2, 3]:
            s.report_transition(
                LabReport,
                report.id,
                'release',
                actor
            )

        if i % 4 == 3:
            amendment = s.new_report(
                LabReport,
                order.id,
                actor,
                report,
                'Synthetic correction'
            )

            amendment.interpretation = 'Corrected interpretation'

            s.report_transition(
                LabReport,
                amendment.id,
                'verify',
                actor
            )

            s.report_transition(
                LabReport,
                amendment.id,
                'release',
                actor
            )

    # --------------------------------------------------
    # SYNTHETIC ULTRASOUND DATA
    # --------------------------------------------------

    ultrasound_names = [
        'Abdomen',
        'Pelvis',
        'Renal',
        'Thyroid',
        'Soft tissue'
    ]

    for i, name in enumerate(ultrasound_names):
        ultrasound_type = UltrasoundType(
            scan_code=f'DEMO-US-{i}',
            scan_name=name,
            expected_duration=20,
            standard_fee=1500 + i * 200
        )

        db.session.add(ultrasound_type)
        db.session.flush()

        order = s.order(
            UltrasoundOrder,
            dict(
                visit_id=visits[10 + i].id,
                ultrasound_type_id=ultrasound_type.id,
                scheduled_time=utcnow() + timedelta(hours=i),
                assigned_operator=actor
            ),
            actor
        )

        report = s.new_report(
            UltrasoundReport,
            order.id,
            actor
        )

        report.findings = 'Synthetic findings.'
        report.impression = 'Demonstration only.'
        report.operator = actor
        report.scan_date = utcnow()

        if i:
            s.report_transition(
                UltrasoundReport,
                report.id,
                'verify',
                actor
            )

        if i > 1:
            s.report_transition(
                UltrasoundReport,
                report.id,
                'release',
                actor
            )

    # --------------------------------------------------
    # SYNTHETIC BILL PAYMENTS
    # --------------------------------------------------

    bills = list(db.session.scalars(select(Bill)))

    for i, bill in enumerate(bills):
        if i % 3:
            amount = (
                bill.final_amount
                if i % 3 == 1
                else bill.final_amount / 2
            )

            s.collect(
                bill.id,
                amount,
                'cash',
                f'seed-payment-{i}',
                actor
            )

    # Commit all synthetic demonstration data.
    db.session.commit()


def seed(password):
    # Stable synthetic record numbers.
    from itertools import count

    sequence = count(1)
    original = s.number

    s.number = lambda prefix: (
        f'DEMO-{prefix}-{next(sequence):06}'
    )

    try:
        return _seed(password)
    finally:
        s.number = original
