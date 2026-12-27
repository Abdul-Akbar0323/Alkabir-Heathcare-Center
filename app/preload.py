"""Read-only bulk loading, so a page needs a few queries instead of one per row."""
from collections import defaultdict
from flask import g
from sqlalchemy import select, func
from .models import db, StockMovement, Payment
from .catalog import MODELS


def warm(model, ids):
    """Load rows together; later db.session.get() calls then need no query."""
    ids = {i for i in ids if i is not None}
    rows = list(db.session.scalars(select(model).where(model.id.in_(ids)))) if ids else []
    # The session only holds weak references, so keep the rows alive for this request.
    g.setdefault('preloaded', []).extend(rows)
    return rows


def warm_refs(objects, columns):
    """Load the records that the foreign key columns of these rows point to."""
    wanted = defaultdict(set)
    for obj in objects:
        for name in columns:
            for key in obj.__table__.c[name].foreign_keys:
                model = MODELS.get(key.column.table.name)
                if model:
                    wanted[model].add(getattr(obj, name))
    for model, ids in wanted.items():
        warm(model, ids)


def grouped(entity, key, ids, order=(), **filters):
    model = MODELS[entity]
    groups = defaultdict(list)
    ids = list(ids)
    if ids:
        query = select(model).where(getattr(model, key).in_(ids)).filter_by(**filters)
        query = query.order_by(*(getattr(model, c[1:]).desc() if c[0] == '-' else getattr(model, c) for c in order), model.id)
        for row in db.session.scalars(query):
            groups[getattr(row, key)].append(row)
    return groups


def warm_entity(entity, ids):
    return warm(MODELS[entity], ids)


def _totals(column, key, ids):
    result = {i: 0 for i in ids}
    if result:
        result.update(db.session.execute(select(key, func.sum(column)).where(key.in_(result)).group_by(key)).all())
    return result


def stock_totals(batch_ids):
    return _totals(StockMovement.quantity_change, StockMovement.batch_id, batch_ids)


def paid_totals(bill_ids):
    return _totals(Payment.amount, Payment.bill_id, bill_ids)
