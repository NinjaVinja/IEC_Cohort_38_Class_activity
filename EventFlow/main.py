"""EventFlow HTTP interface."""
from contextlib import asynccontextmanager
from datetime import date as Day
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Path as RoutePath, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

import auth
import schemas as s
import services as svc
from db import Base, engine, session


@asynccontextmanager
async def lifespan(app):
    """Create missing tables and close connections on exit."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="EventFlow | Acme Corp", lifespan=lifespan, version="1.0")
DB = Annotated[AsyncSession, Depends(session)]
Key = Annotated[int, RoutePath(gt=0, le=2147483647)]
Skip = Annotated[int, Query(ge=0, le=10000000)]
Limit = Annotated[int, Query(ge=1, le=100)]


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    """Avoid echoing submitted passwords in validation errors."""
    errors = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return JSONResponse({"detail": errors}, status_code=422)


def identity(token: Annotated[HTTPAuthorizationCredentials | None, Depends(auth.bearer)]):
    """Resolve the employee from a bearer token."""
    return auth.identify(token)


UID = Annotated[int, Depends(identity)]


@app.get("/", include_in_schema=False)
async def home():
    """Serve the same-origin dashboard."""
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/auth/signup", tags=["Accounts"],
          response_model=s.Employee, status_code=201)
async def signup(db: DB, data: s.Signup):
    """Create an employee account."""
    return await svc.signup(db, data)


@app.post("/auth/login", tags=["Accounts"],
          response_model=s.Token, status_code=200)
async def login(db: DB, data: s.Login):
    """Exchange credentials for a bearer token."""
    return await svc.login(db, data)


@app.post("/events", tags=["Events"],
          response_model=s.EventView, status_code=201)
async def create(db: DB, data: s.EventCreate, uid: UID):
    """Schedule an event as organizer."""
    return await svc.create(db, data, uid)


@app.get("/events", tags=["Events"],
          response_model=list[s.EventView], status_code=200)
async def events(db: DB, skip: Skip = 0, limit: Limit = 10,
                 title: str | None = None, date: Day | None = None):
    """Browse public events by title and date."""
    return await svc.events(db, skip, limit, title, date)


@app.get("/events/{id}", tags=["Events"],
          response_model=s.EventView, status_code=200)
async def event(db: DB, id: Key):
    """Read a public event."""
    return await svc.event(db, id)


@app.put("/events/{id}", tags=["Events"],
          response_model=s.EventView, status_code=200)
async def update(db: DB, id: Key, data: s.EventUpdate, uid: UID):
    """Replace an event you organize."""
    return await svc.change(db, id, uid, data)


@app.delete("/events/{id}", tags=["Events"],
          response_model=None, status_code=204)
async def remove(db: DB, id: Key, uid: UID):
    """Delete an event and its registrations."""
    return await svc.change(db, id, uid)


@app.post("/events/{id}/registrations", tags=["Registrations"],
          response_model=s.Seat, status_code=201)
async def register(db: DB, id: Key, data: s.Booking, uid: UID):
    """Reserve one seat with attending set to true."""
    return await svc.register(db, id, uid, data)


@app.get("/events/{id}/registrations", tags=["Registrations"],
          response_model=list[s.Seat], status_code=200)
async def seats(db: DB, id: Key, uid: UID, skip: Skip = 0, limit: Limit = 10):
    """List confirmed seats while signed in."""
    return await svc.seats(db, id, skip, limit)


@app.delete("/registrations/{id}", tags=["Registrations"],
          response_model=None, status_code=204)
async def cancel(db: DB, id: Key, uid: UID):
    """Cancel your own registration by registration ID."""
    return await svc.cancel(db, id, uid)
