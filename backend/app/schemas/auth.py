from typing import Literal

from pydantic import BaseModel, Field

UserRole = Literal[
    "student",
    "supervisor",
    "admin",
    "examiner",
    "programme_coordinator",
]


class AuthLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)


class AuthUser(BaseModel):
    id: str
    username: str
    name: str
    email: str
    role: UserRole


class AuthSession(BaseModel):
    user: AuthUser
    permissions: list[str]
    landing_page: str
