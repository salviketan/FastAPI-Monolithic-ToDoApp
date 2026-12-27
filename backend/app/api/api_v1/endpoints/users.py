from datetime import timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud, models, schemas
from app.api import deps
from app.core.auth import (
    create_access_token,
    hash_password,
    oauth2_scheme,
    verify_access_token,
    verify_password,
)
from app.core.config import settings

router = APIRouter()


@router.get(
    "",
    response_model=list[schemas.User],
)
async def get_users(
    db: Annotated[AsyncSession, Depends(deps.get_db)],
    skip: int = 0,
    limit: int = 100,
) -> list[models.User]:
    users: list[models.User] = await crud.user.get_multi(
        db,
        skip=skip,
        limit=limit,
    )

    return users


@router.post(
    "",
    response_model=schemas.User,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    *,
    user_in: schemas.UserCreate,
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    user_in_data: dict[str, Any] = jsonable_encoder(user_in)
    user: list[models.User] | None = await crud.user.get_by_kwargs(
        db=db,
        kwargs={"email": user_in_data["email"]},
    )
    if user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with email already exists.",
        )
    user_in_data["username"] = user_in_data["email"]
    user_in_data["hashed_password"] = hash_password(
        password=user_in.hashed_password.get_secret_value(),
    )
    user = await crud.user.create_from_dict(db, obj_in_data=user_in_data)
    return user


@router.post(
    "/token",
    response_model=schemas.Token,
    status_code=status.HTTP_201_CREATED,
)
async def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    user: list[crud.User] | None = await crud.user.get_by_kwargs(
        db=db,
        kwargs={"email": form_data.username},
    )
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expiry = timedelta(minutes=settings.TOKEN_EXPIRE_MINUTES)
    access_token: str = create_access_token(
        {"sub": str(user.id)},
        expires_delta=access_token_expiry,
    )

    token = schemas.Token(access_token=access_token, token_type="bearer")

    return token


@router.get(
    "/me",
    response_model=schemas.UserPrivate,
    status_code=status.HTTP_200_OK,
)
async def get_user_details(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    user_id: str | None = verify_access_token(token=token)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id_int = int(user_id)
    except (TypeError, ValueError) as err:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from err

    user: Any = await crud.user.get(db=db, idx=user_id_int)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


@router.get(
    "/{id}",
    response_model=schemas.User,
    status_code=status.HTTP_200_OK,
)
async def get_user(
    id: int,  # noqa: A002
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    user: models.User | None = await crud.user.get(db, idx=id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User doesn't exists.",
        )

    return user


@router.patch(
    "/{id}",
    response_model=schemas.User,
    status_code=status.HTTP_200_OK,
)
async def update_user(
    *,
    id: int,  # noqa: A002
    user_in: schemas.UserUpdate,
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    user: models.User | None = await crud.user.get(db=db, idx=id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User doesn't exists.",
        )
    user = await crud.user.update(db=db, db_obj=user, obj_in=user_in)

    return user


@router.delete(
    "/{id}",
    response_model=schemas.User,
    status_code=status.HTTP_200_OK,
)
async def delete_user(
    *,
    id: int,  # noqa: A002
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    user: models.User | None = await crud.user.get(db=db, idx=id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User doesn't exists.",
        )
    user = await crud.user.remove(db=db, idx=id)

    return user
