from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    """Схема создания и изменения категории."""
    name: Annotated[str, Field(
        min_length=3,
        max_length=50,
        description='Название категории (3-50 символов)'
    )]
    parent_id: Annotated[int | None, Field(
        None,
        description='ID родительской категории, если есть'
    )]


class Category(CategoryCreate):
    """Схема категории в ответе API."""
    id: Annotated[int, Field(
        description='Уникальный идентификатор категории'
    )]
    is_active: Annotated[bool, Field(
        description='Активность категории'
    )]

    model_config = ConfigDict(from_attributes=True)
