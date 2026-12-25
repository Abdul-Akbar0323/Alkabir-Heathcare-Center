"""Figures for the overview page. Everything here is read from the database."""
import math
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select, func
from .models import db, Patient, Appointment, Visit, LabOrder, UltrasoundOrder
from .catalog import can

ZONE = ZoneInfo('Asia/Karachi')
RANGES = {'all': 'All time', 'today': 'Today', 'week': 'This week', 'month': 'This month', 'custom': 'Custom range'}


def _local(value):
    # Stored datetimes are naive UTC.
    return value.replace(tzinfo=timezone.utc).astimezone(ZONE).date()


def _count(model, *clauses):
    return db.session.scalar(select(func.count()).select_from(model).where(*clauses))


def _dates(column):
    return [_local(v) for v in db.session.scalars(select(column)) if v]


def _change(now, before):
    if not before:
        return None
    return round((now - before) * 100 / before, 1)


def _month_start(day, back=0):
    index = day.year * 12 + day.month - 1 - back
    return day.replace(year=index // 12, month=index % 12 + 1, day=1)


def _axis(peak):
    step = max(1, math.ceil(peak / 4))
    return step * 4, [step * i for i in range(4, -1, -1)]


def _monthly(today, first, second):
    months = [_month_start(today, back) for back in range(5, -1, -1)]
    a = Counter((d.year, d.month) for d in first)
    b = Counter((d.year, d.month) for d in second)
    rows = [dict(label=m.strftime('%b'), a=a[m.year, m.month], b=b[m.year, m.month]) for m in months]
    top, ticks = _axis(max(max(r['a'], r['b']) for r in rows))
    return dict(rows=rows, top=top, ticks=ticks)


def build(user, chosen, first=None, last=None):
    now = datetime.now(ZONE)
    today = now.date()
    this_month = _month_start(today)
    last_month = _month_start(today, 1)
    chosen = chosen if chosen in RANGES else 'all'
    try:
        first, last = date.fromisoformat(first or ''), date.fromisoformat(last or '')
        valid = date(2000, 1, 1) <= first <= last <= date(2100, 1, 1)
    except ValueError:
        valid = False
    if chosen == 'custom' and not valid:
        chosen = 'all'
    data = dict(
        greeting='Good morning' if now.hour < 12 else 'Good afternoon' if now.hour < 17 else 'Good evening',
        range=chosen, ranges=RANGES, date_text=now.strftime('%a, %b %d, %Y'), time_text=now.strftime('%I:%M %p'), cards=[], today_count=None,
    )

    if can(user, 'patient'):
        added = _dates(Patient.registration_date)
        total = _count(Patient)
        new = sum(d >= this_month for d in added)
        previous = sum(last_month <= d < this_month for d in added)
        data['cards'].append(dict(entity='patient', title='Total Patients', icon='patient', total=total,
                                  change=_change(new, previous), note='new vs last month',
                                  parts=[('New this month', new), ('Earlier', total - new)]))
        genders = Counter((g or '').strip().lower() for g in db.session.scalars(select(Patient.gender)))
        share = lambda n: round(n * 100 / total, 1) if total else 0
        data['gender'] = dict(total=total, male=share(genders['male']), female=share(genders['female']),
                              other=share(total - genders['male'] - genders['female']))

    if can(user, 'lab_order'):
        dates = _dates(LabOrder.request_date)
        data['cards'].append(dict(
            entity='lab_order', title='Laboratory', icon='lab', total=_count(LabOrder),
            change=_change(sum(d >= this_month for d in dates), sum(last_month <= d < this_month for d in dates)),
            note='orders vs last month',
            parts=[('Pending', _count(LabOrder, LabOrder.status == 'requested')),
                   ('Completed', _count(LabOrder, LabOrder.status == 'completed'))]))

    if can(user, 'appointment'):
        rows = [(_local(start), status) for start, status in
                db.session.execute(select(Appointment.scheduled_start, Appointment.status))]
        data['today_count'] = sum(d == today and s != 'cancelled' for d, s in rows)
        data['cards'].append(dict(
            entity='appointment', title='Appointments', icon='appointment', total=len(rows),
            change=_change(sum(this_month <= d < _month_start(today, -1) for d, _ in rows),
                           sum(last_month <= d < this_month for d, _ in rows)),
            note='vs last month',
            parts=[('Upcoming', sum(d >= today and s in ('scheduled', 'checked_in') for d, s in rows)),
                   ('Completed', sum(s == 'completed' for _, s in rows))]))

        start = end = before = None
        if chosen == 'today':
            start, end, before = today, today + timedelta(days=1), today - timedelta(days=1)
        elif chosen == 'custom':
            start, end = first, last + timedelta(days=1)
            before = start - (end - start)
        elif chosen == 'week':
            start = today - timedelta(days=(today.weekday() + 1) % 7)  # weeks start on Sunday
            end, before = start + timedelta(days=7), start - timedelta(days=7)
        elif chosen == 'month':
            start, end, before = this_month, _month_start(today, -1), last_month
        inside = [(d, s) for d, s in rows if start is None or start <= d < end]
        week = [dict(label=name, done=0, open=0, cancelled=0) for name in
                ('Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat')]
        for d, status in inside:
            key = 'done' if status == 'completed' else 'cancelled' if status == 'cancelled' else 'open'
            week[(d.weekday() + 1) % 7][key] += 1
        top, ticks = _axis(max(w['done'] + w['open'] + w['cancelled'] for w in week))
        previous = sum(before <= d < start for d, _ in rows) if start else 0
        data['analytics'] = dict(days=week, total=len(inside), top=top, ticks=ticks,
                                 change=_change(len(inside), previous),
                                 versus='vs previous ' + {'today': 'day', 'week': 'week', 'month': 'month'}.get(chosen, 'period'),
                                 first=first if chosen == 'custom' else '', last=last if chosen == 'custom' else '')

        if can(user, 'visit'):
            visits = _dates(Visit.visit_date)
            sunday = today - timedelta(days=(today.weekday() + 1) % 7)
            days = [sunday + timedelta(days=i) for i in range(7)]
            wk = [dict(label=x.strftime('%a'), a=sum(d == x and s != 'cancelled' for d, s in rows), b=visits.count(x)) for x in days]
            top, ticks = _axis(max(max(r['a'], r['b']) for r in wk))
            data['weekly'] = dict(rows=wk, top=top, ticks=ticks)
            data['activity'] = _monthly(today, [d for d, s in rows if s != 'cancelled'], _dates(Visit.visit_date))

    if can(user, 'lab_order') and can(user, 'ultrasound_order'):
        data['diagnostics'] = _monthly(today, _dates(LabOrder.request_date), _dates(UltrasoundOrder.request_date))
    return data