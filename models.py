"""
Pydantic models for request validation and API responses.

Think of these models as a security guard at the door:
they check incoming JSON before it ever touches PostgreSQL.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    """Used by POST /signup and PUT /users/{user_id} (full user record)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "KXN",
                "age": 25,
                "gender": "M",
            }
        }
    )

    username: str = Field(..., min_length=1, max_length=50, description="Required username (1-50 chars)")
    age: Optional[int] = Field(default=None, ge=0, le=150, description="Optional age (0-150)")
    gender: Optional[str] = Field(default=None, max_length=10, description="Optional gender (up to 10 chars)")


class UserUpdate(BaseModel):
    """Used by PATCH /users/{user_id} (only send the fields you want to change)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "age": 26,
            }
        }
    )

    username: Optional[str] = Field(default=None, min_length=1, max_length=50, description="New username")
    age: Optional[int] = Field(default=None, ge=0, le=150, description="New age")
    gender: Optional[str] = Field(default=None, max_length=10, description="New gender")


class UserResponse(BaseModel):
    """Represents one row from the PostgreSQL users table."""

    id: int
    username: str
    age: Optional[int] = None
    gender: Optional[str] = None


class SignupResponse(BaseModel):
    """Response returned after creating a new user."""

    message: str
    user: UserResponse


class UserUpdateResponse(BaseModel):
    """Response returned after updating a user (PUT or PATCH)."""

    message: str
    user: UserResponse


class DeleteResponse(BaseModel):
    """Response returned after deleting a user."""

    message: str
    deleted_user: UserResponse


class CountResponse(BaseModel):
    """Response returned by GET /users/count."""

    total_users: int
