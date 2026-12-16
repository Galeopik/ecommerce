from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import is_admin
from app.db_depends import get_async_db
from app.models.categories import Category as CategoryModel
from app.models.users import User as UserModel
from app.schemas.categories import Category as CategorySchema
from app.schemas.categories import CategoryCreate

categories_router = APIRouter(
    prefix='/categories',
    tags=['categories'],
)


@categories_router.get(
    '/',
    response_model=list[CategorySchema],
    status_code=status.HTTP_200_OK
)
async def get_all_categories(db: AsyncSession = Depends(get_async_db)):
    """Возвращает список активных категорий товаров."""
    categories = await db.scalars(select(CategoryModel).where(
        CategoryModel.is_active.is_(True)
    ))
    return categories.all()


@categories_router.post(
    '/',
    response_model=CategorySchema,
    status_code=status.HTTP_201_CREATED
)
async def create_category(
    category: CategoryCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(is_admin)
):
    """Создаёт категорию товаров."""
    if category.parent_id is not None:
        result = await db.scalars(select(CategoryModel).where(
            CategoryModel.id == category.parent_id,
            CategoryModel.is_active.is_(True)
        ))
        parent = result.first()
        if parent is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Родительская категория не найдена'
            )
    db_category = CategoryModel(**category.model_dump())
    db.add(db_category)
    await db.commit()
    return db_category


@categories_router.put(
    '/{category_id}',
    response_model=CategorySchema
)
async def update_category(
    category_id: int,
    category: CategoryCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(is_admin)
):
    """Обновляет данные категории."""
    result = await db.scalars(select(CategoryModel).where(
        CategoryModel.id == category_id, CategoryModel.is_active.is_(True)
    ))
    db_category = result.first()
    if db_category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Категория не найдена'
        )
    if category.parent_id is not None:
        result = await db.scalars(select(CategoryModel).where(
            CategoryModel.id == category.parent_id,
            CategoryModel.is_active.is_(True)
        ))
        parent = result.first()
        if parent is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Родительская категория не найдена'
            )
    await db.execute(update(CategoryModel).where(
        CategoryModel.id == category_id
    ).values(**category.model_dump()))
    await db.commit()
    return db_category


@categories_router.delete(
    '/{category_id}',
    status_code=status.HTTP_200_OK
)
async def delete_category(
    category_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(is_admin)
):
    """Деактивирует категорию товаров."""
    category = await db.scalars(select(CategoryModel).where(
        CategoryModel.id == category_id, CategoryModel.is_active.is_(True)
    ))
    category = category.first()
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Категория не найдена'
        )
    await db.execute(update(CategoryModel).where(
        CategoryModel.id == category_id
    ).values(is_active=False))
    await db.commit()
    return {'status': 'Успешно', 'message': 'Категория теперь неактивна'}
