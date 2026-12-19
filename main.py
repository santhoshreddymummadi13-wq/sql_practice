"""
FastAPI User Management / Signup API connected to PostgreSQL.

How a request flows:
Client (Swagger/Postman) --JSON--> FastAPI (validates with Pydantic)
--> database.py (runs parameterized SQL via Psycopg 3) --> PostgreSQL
--> returns row as dict --> FastAPI sends JSON response back.
"""

from typing import List, Literal, Optional

import psycopg
from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import JSONResponse

import database
from models import (
    CountResponse,
    DeleteResponse,
    SignupResponse,
    UserCreate,
    UserResponse,
    UserUpdate,
    UserUpdateResponse,
)

app = FastAPI(
    title="User Management / Signup API",
    description="Beginner-friendly Python + FastAPI + PostgreSQL (Psycopg 3) practice API.",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Global error handlers (keep endpoints clean and never leak passwords)
# ---------------------------------------------------------------------------


@app.exception_handler(ValueError)
async def handle_value_error(request, exc: ValueError):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": str(exc)},
    )


@app.exception_handler(psycopg.OperationalError)
async def handle_db_connection_error(request, exc: psycopg.OperationalError):
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "detail": (
                "Could not connect to PostgreSQL. Make sure PostgreSQL is running "
                "and check your .env settings."
            )
        },
    )


@app.exception_handler(psycopg.Error)
async def handle_db_error(request, exc: psycopg.Error):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "A database error occurred while executing the query."},
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.get("/", tags=["Health"])
def read_root():
    """Quick check to verify the FastAPI server is running."""
    return {
        "message": "FastAPI + PostgreSQL User API is running.",
        "docs": "http://127.0.0.1:8000/docs",
    }


@app.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    response_model=SignupResponse,
    tags=["Users"],
)
def signup(user: UserCreate):
    """INSERT: Create a new user in PostgreSQL."""
    created_user = database.insert_user(
        username=user.username,
        age=user.age,
        gender=user.gender,
    )
    return {
        "message": "User created successfully",
        "user": created_user,
    }


@app.get(
    "/users",
    response_model=List[UserResponse],
    tags=["Users"],
)
def list_users(
    gender: Optional[str] = Query(default=None, max_length=10, description="Filter by gender (WHERE)"),
    min_age: Optional[int] = Query(default=None, ge=0, le=150, description="Minimum age filter (>=)"),
    max_age: Optional[int] = Query(default=None, ge=0, le=150, description="Maximum age filter (<=)"),
    match: Literal["and", "or"] = Query(default="and", description="Combine filters with AND or OR"),
    sort_by: Literal["id", "username", "age", "gender"] = Query(default="id", description="Column for ORDER BY"),
    order: Literal["asc", "desc"] = Query(default="asc", description="Sort direction: asc or desc"),
    limit: Optional[int] = Query(default=None, ge=1, le=100, description="Max number of rows (LIMIT)"),
):
    """SELECT: List all users, with optional WHERE, AND, OR, ORDER BY, and LIMIT."""
    return database.get_users(
        gender=gender,
        min_age=min_age,
        max_age=max_age,
        match=match,
        sort_by=sort_by,
        order=order,
        limit=limit,
    )


@app.get(
    "/users/count",
    response_model=CountResponse,
    tags=["Users"],
)
def get_user_count():
    """COUNT: Return the total number of users in the users table."""
    # Defined BEFORE /users/{user_id} so 'count' is not treated as an integer ID.
    return {"total_users": database.count_users()}


@app.get(
    "/users/{user_id}",
    response_model=UserResponse,
    tags=["Users"],
)
def get_user(user_id: int):
    """SELECT with WHERE id: Retrieve one user by ID."""
    user = database.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )
    return user


@app.put(
    "/users/{user_id}",
    response_model=UserUpdateResponse,
    tags=["Users"],
)
def replace_user(user_id: int, user: UserCreate):
    """UPDATE (full): Replace username, age, and gender for an existing user."""
    updated_user = database.update_user_full(
        user_id=user_id,
        username=user.username,
        age=user.age,
        gender=user.gender,
    )
    if updated_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )
    return {
        "message": "User updated successfully",
        "user": updated_user,
    }


@app.patch(
    "/users/{user_id}",
    response_model=UserUpdateResponse,
    tags=["Users"],
)
def patch_user(user_id: int, user: UserUpdate):
    """UPDATE (partial): Change only the fields included in the JSON body."""
    fields_to_update = user.model_dump(exclude_unset=True)

    if not fields_to_update:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update",
        )

    if "username" in fields_to_update and fields_to_update["username"] is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="username cannot be null",
        )

    updated_user = database.update_user_partial(user_id, fields_to_update)
    if updated_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )
    return {
        "message": "User updated successfully",
        "user": updated_user,
    }


@app.delete(
    "/users/{user_id}",
    response_model=DeleteResponse,
    tags=["Users"],
)
def remove_user(user_id: int):
    """DELETE: Remove a user from PostgreSQL by ID."""
    deleted_user = database.delete_user(user_id)
    if deleted_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} not found",
        )
    return {
        "message": "User deleted successfully",
        "deleted_user": deleted_user,
    }
