"""Validated inputs and public API representations."""
from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class Input(BaseModel):
    """Reject unexpected fields, including forged ownership identifiers."""
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    """Credentials for a short-lived session."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Signup(Login):
    """New employee details."""
    name: Label


class Output(BaseModel):
    """Read fields from ORM objects."""
    model_config = ConfigDict(from_attributes=True)


class Employee(Output):
    """Safe account details."""
    id: int
    name: str


class Token(BaseModel):
    """Bearer token and authenticated employee ID."""
    access_token: str
    user_id: int
    token_type: str = "bearer"


class EventCreate(Input):
    """All fields needed to schedule an event."""
    title: Label = Field(examples=["Python workshop"])
    location: Label = Field(examples=["Lahore"])
    description: Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=1, max_length=3000
    )] = Field(examples=["Hands-on session"])
    event_date: date = Field(examples=["2027-01-15"])
    max_capacity: int = Field(strict=True, gt=0, le=1000000, examples=[30])


class EventUpdate(EventCreate):
    """PUT replaces all editable fields."""


class EventView(EventCreate):
    """Saved event and its organizer."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_by: int


class Booking(Input):
    """Attendee identity comes exclusively from the signed token."""
    attending: bool = Field(strict=True, examples=[True])


class Seat(Output):
    """Confirmed registration."""
    id: int
    event_id: int
    user_id: int
    registered_at: datetime
