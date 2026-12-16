import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import (create_access_token, create_refresh_token, hash_password,
                      verify_password)
from app.config import ALGORITHM, SECRET_KEY
from app.db_depends import get_async_db
from app.models.users import User as UserModel
from app.schemas.user import RefreshTokenRequest
from app.schemas.user import User as UserSchema
from app.schemas.user import UserCreate

user_router = APIRouter(prefix='/users', tags=['users'])


@user_router.post(
    '/',
    response_model=UserSchema,
    status_code=status.HTTP_201_CREATED
)
async def create_user(
    user: UserCreate,
    db: AsyncSession = Depends(get_async_db)
):
    """Создаёт учётную запись пользователя."""
    result = await db.scalars(select(UserModel).where(
        UserModel.email == user.email
    ))
    if result.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Данный email уже зарегистрирован'
        )

    db_user = UserModel(
        email=user.email,
        hashed_password=hash_password(user.password),
        role=user.role
    )
    db.add(db_user)
    await db.commit()
    return db_user


@user_router.post('/token')
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_async_db)
):
    """Проверяет учётные данные и выдаёт токены доступа."""
    result = await db.scalars(select(UserModel).where(
        UserModel.email == form_data.username,
        UserModel.is_active.is_(True)
    ))
    user = result.first()
    if not user or not verify_password(
        form_data.password, user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Неверная почта или пароль',
            headers={'WWW-Authenticate': 'Bearer'}
        )
    access_token = create_access_token(data={
        'sub': user.email, 'role': user.role, 'id': user.id
    })
    refresh_token = create_refresh_token(data={
        'sub': user.email, 'role': user.role, 'id': user.id
    })
    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'bearer'
    }


@user_router.post('/refresh_token')
async def refresh_token(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """Обновляет токен обновления пользователя."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Could not validate refresh token',
        headers={'WWW-Authenticate': 'Bearer'},
    )

    old_refresh_token = body.refresh_token

    try:
        payload = jwt.decode(
            old_refresh_token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        email: str | None = payload.get('sub')
        token_type: str | None = payload.get('token_type')

        if email is None or token_type != 'refresh':
            raise credentials_exception

    except jwt.ExpiredSignatureError:
        raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    result = await db.scalars(
        select(UserModel).where(
            UserModel.email == email,
            UserModel.is_active.is_(True)
        )
    )
    user = result.first()
    if user is None:
        raise credentials_exception

    new_refresh_token = create_refresh_token(
        data={'sub': user.email, 'role': user.role, 'id': user.id}
    )

    return {
        'refresh_token': new_refresh_token,
        'token_type': 'bearer',
    }


@user_router.post('/new_access_token')
async def new_access_token(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_async_db)
):
    """Создаёт новый токен доступа по токену обновления."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Could not validate access token',
        headers={'WWW-Authenticate': 'Bearer'},
    )

    refresh_token = body.refresh_token

    try:
        payload = jwt.decode(
            refresh_token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        email: str | None = payload.get('sub')
        token_type: str | None = payload.get('token_type')

        if email is None or token_type != 'refresh':
            raise credentials_exception
    except jwt.ExpiredSignatureError:
        raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception

    result = await db.scalars(
        select(UserModel).where(
            UserModel.email == email,
            UserModel.is_active.is_(True)
        )
    )
    user = result.first()
    if user is None:
        raise credentials_exception

    new_token = create_access_token(
        data={'sub': user.email, 'role': user.role, 'id': user.id}
    )
    return {
        'access_token': new_token,
        'token_type': 'bearer'
    }
