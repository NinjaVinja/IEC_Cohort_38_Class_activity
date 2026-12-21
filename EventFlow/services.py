"""Event workflows and transactional business rules."""
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

import auth
from models import Event, Registration, User


async def save(db, row):
    """Commit new or changed rows, rolling back integrity conflicts."""
    db.add(row)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "Already exists or related record changed") from exc
    return row


async def signup(db, data):
    """Hash passwords off the event loop."""
    hashed = await run_in_threadpool(auth.passwords.hash, data.password)
    return await save(db, User(name=data.name, email=data.email.lower(), password_hash=hashed))


async def login(db, data):
    """Verify credentials without disclosing account details."""
    user = await db.scalar(select(User).where(User.email == data.email.lower()))
    if not user or not await run_in_threadpool(
        auth.passwords.verify, data.password, user.password_hash
    ):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": auth.issue(user.id), "user_id": user.id}


async def events(db, skip, limit, title, day):
    """Combine literal substring search with date and stable pagination."""
    query = select(Event)
    if title:
        query = query.where(Event.title.icontains(title, autoescape=True))
    if day:
        query = query.where(Event.event_date == day)
    query = query.order_by(Event.event_date, Event.id).offset(skip).limit(limit)
    return (await db.scalars(query)).all()


async def event(db, key, lock=False):
    """Optionally serialize changes to this event across workers."""
    row = await db.get(Event, key, with_for_update=lock)
    if not row:
        raise HTTPException(404, "Event not found")
    return row


async def create(db, data, uid):
    """Assign ownership from the verified identity."""
    return await save(db, Event(**data.model_dump(), created_by=uid))


async def count(db, key):
    """Count seats in the current transaction."""
    return await db.scalar(select(func.count(Registration.id)).where(
        Registration.event_id == key
    ))


async def change(db, key, uid, data=None):
    """Replace or delete an owned event without invalidating capacity."""
    row = await event(db, key, True)
    if row.created_by != uid:
        raise HTTPException(403, "Only the organizer can change this event")
    if data is None:
        await db.delete(row)
        await db.commit()
        return None
    if data.max_capacity < await count(db, key):
        raise HTTPException(409, "Capacity below confirmed attendance")
    for field, value in data.model_dump().items():
        setattr(row, field, value)
    return await save(db, row)


async def register(db, key, uid, data):
    """Hold the parent lock until the seat is committed to prevent overbooking."""
    if not data.attending:
        raise HTTPException(422, "Confirm attendance to register")
    row = await event(db, key, True)
    existing = await db.scalar(select(Registration.id).filter_by(event_id=key, user_id=uid))
    if existing:
        raise HTTPException(409, "You already registered")
    if await count(db, key) >= row.max_capacity:
        raise HTTPException(409, "Event is full")
    return await save(db, Registration(event_id=key, user_id=uid))


async def seats(db, key, skip, limit):
    """List registration IDs and employee IDs without exposing emails."""
    await event(db, key)
    query = select(Registration).filter_by(event_id=key).order_by(Registration.id)
    return (await db.scalars(query.offset(skip).limit(limit))).all()


async def cancel(db, key, uid):
    """Allow only the attendee to release their own seat."""
    row = await db.get(Registration, key, with_for_update=True)
    if not row:
        raise HTTPException(404, "Registration not found")
    if row.user_id != uid:
        raise HTTPException(403, "Only the attendee can cancel")
    await db.delete(row)
    await db.commit()
