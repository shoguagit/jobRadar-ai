from pydantic import BaseModel, EmailStr, Field
from datetime import datetime


class UserCreate(BaseModel):
    """Lo que el cliente manda para registrarse."""
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str | None = None
    job_title: str | None = None
    skills: str | None = None
    location_preference: str | None = None


class UserLogin(BaseModel):
    """Lo que el cliente manda para hacer login."""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """Lo que la API devuelve — nunca incluye el password."""
    id: int
    email: str
    full_name: str | None
    job_title: str | None
    skills: str | None
    location_preference: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}  # permite crear desde modelo SQLAlchemy


class UserUpdate(BaseModel):
    """Campos opcionales para actualizar el perfil."""
    full_name: str | None = None
    job_title: str | None = None
    skills: str | None = None
    location_preference: str | None = None
    min_salary: float | None = None