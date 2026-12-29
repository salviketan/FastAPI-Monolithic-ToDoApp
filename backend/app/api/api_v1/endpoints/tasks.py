from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app import crud, models, schemas
from app.api import deps
from app.core.auth import CurrentUser

router = APIRouter()


@router.get(
    "",
    response_model=list[schemas.Task],
)
async def get_tasks(
    db: Annotated[AsyncSession, Depends(deps.get_db)],
    skip: int = 0,
    limit: int = 100,
) -> list[models.Task]:
    tasks: list[models.Task] = await crud.task.get_multi(
        db,
        skip=skip,
        limit=limit,
        options=[
            selectinload(models.Task.owner),
        ],
    )

    return tasks


@router.post(
    "",
    response_model=schemas.Task,
    status_code=status.HTTP_201_CREATED,
)
async def create_task(
    *,
    task_in: schemas.TaskCreate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    task_in_data: dict[str, Any] = jsonable_encoder(task_in)

    task: list[models.Task] | None = await crud.task.get_by_kwargs(
        db=db,
        kwargs={"name": task_in_data["name"], "owner_id": current_user.id},
    )
    if task:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task already exists.",
        )

    task_in_data["owner_id"] = current_user.id
    task = await crud.task.create_from_dict(
        db,
        obj_in_data=task_in_data,
        refresh_attrs=[
            "owner",
        ],
    )

    return task


@router.get(
    "/{id}",
    response_model=schemas.Task,
    status_code=status.HTTP_200_OK,
)
async def get_task(
    *,
    id: int,  # noqa: A002
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    task: models.Task | None = await crud.task.get(
        db=db,
        idx=id,
        options=[
            selectinload(models.Task.owner),
        ],
    )
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task doesn't exists.",
        )
    return task


@router.patch(
    "/{id}",
    response_model=schemas.Task,
    status_code=status.HTTP_200_OK,
)
async def update_task(
    *,
    id: int,  # noqa: A002
    task_in: schemas.TaskUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    task: models.Task | None = await crud.task.get(
        db=db,
        idx=id,
    )
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task doesn't exists.",
        )

    if task.id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task.",
        )

    task = await crud.task.update(
        db=db,
        db_obj=task,
        obj_in=task_in,
        refresh_attributes=[
            "owner",
        ],
    )

    return task


@router.delete(
    "/{id}",
    response_model=schemas.Task,
    status_code=status.HTTP_200_OK,
)
async def delete_task(
    *,
    id: int,  # noqa: A002
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(deps.get_db)],
) -> Any:
    task: models.Task | None = await crud.task.get(db=db, idx=id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task doesn't exists.",
        )

    if task.id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this task.",
        )

    task = await crud.task.remove(
        db=db,
        idx=id,
        options=[
            selectinload(models.Task.owner),
        ],
    )

    return task
