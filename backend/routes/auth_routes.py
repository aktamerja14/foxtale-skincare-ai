from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from backend.database import users_collection
from backend.models import SkinProfileUpdate, TokenResponse, UserLogin, UserRegister
from backend.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Auth"])


def _public_user(user: dict) -> dict:
    return {
        "id": str(user["_id"]),
        "name": user.get("name"),
        "email": user.get("email"),
        "skin_type": user.get("skin_type"),
        "concerns": user.get("concerns"),
    }


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister) -> TokenResponse:
    document = {
        "name": payload.name,
        "email": payload.email.lower(),
        "password_hash": hash_password(payload.password),
        "skin_type": payload.skin_type,
        "concerns": payload.concerns or [],
        "created_at": datetime.now(timezone.utc),
    }
    try:
        await users_collection.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    token = create_access_token({"sub": document["email"]})
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin) -> TokenResponse:
    user = await users_collection.find_one({"email": payload.email.lower()})
    if user is None or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": user["email"]})
    return TokenResponse(access_token=token)


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)) -> dict:
    return _public_user(current_user)


@router.put("/profile")
async def update_profile(
    payload: SkinProfileUpdate,
    current_user: dict = Depends(get_current_user),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile fields to update",
        )

    await users_collection.update_one(
        {"email": current_user["email"]},
        {"$set": updates},
    )
    updated = await users_collection.find_one({"email": current_user["email"]})
    return _public_user(updated)
