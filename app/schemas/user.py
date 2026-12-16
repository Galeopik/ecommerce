from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Схема регистрации пользователя."""
    email: Annotated[EmailStr, Field(description='Email пользователя')]
    password: Annotated[
        str,
        Field(
            min_length=8,
            description='Пароль (минимум 8 символов)',
        ),
    ]
    role: Annotated[
        str,
        Field(
            default='buyer',
            pattern='^(buyer|seller)$',
            description='Роль покупателя или продавца',
        ),
    ]


class User(BaseModel):
    """Схема пользователя в ответе API."""
    id: Annotated[int, Field()]
    email: Annotated[EmailStr, Field()]
    is_active: Annotated[bool, Field()]
    role: Annotated[str, Field()]
    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    """Схема запроса на обновление токена."""
    refresh_token: Annotated[str, Field()]
