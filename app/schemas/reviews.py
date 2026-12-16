from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field


class ReviewCreate(BaseModel):
    """Схема создания отзыва."""
    product_id: Annotated[int, Field(description='Ключ продукта')]
    comment: Annotated[str | None, Field(None, description='Комментарий')]
    grade: Annotated[int, Field(ge=1, le=5)]


class ReviewSchema(ReviewCreate):
    """Схема отзыва в ответе API."""
    id: Annotated[int, Field(description='Ключ отзыва')]
    user_id: Annotated[int, Field(description='Ключ пользователя')]
    comment_date: Annotated[datetime, Field(description='Дата отзыва')]
    is_active: Annotated[bool, Field(description='Активен ли комментарий')]
