from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import func

from app.auth import get_current_buyer, get_current_user
from app.db_depends import get_async_db
from app.models.products import Product as ProductModel
from app.models.reviews import Reviews as ReviewModel
from app.models.users import User as UserModel
from app.schemas.reviews import ReviewCreate, ReviewSchema

review_router = APIRouter(
    prefix='/reviews',
    tags=['reviews'],
)


async def update_product_rating(db: AsyncSession, product_id: int):
    """Пересчитывает рейтинг товара по активным отзывам."""
    result = await db.execute(
        select(func.avg(ReviewModel.grade)).where(
            ReviewModel.product_id == product_id,
            ReviewModel.is_active.is_(True)
        )
    )
    avg_rating = result.scalar() or 0.0
    product = await db.get(ProductModel, product_id)
    product.rating = avg_rating


@review_router.get(
    '/',
    response_model=list[ReviewSchema],
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK
)
async def read_all_reviews(db: AsyncSession = Depends(get_async_db)):
    """Возвращает список активных отзывов."""
    reviews = await db.scalars(select(ReviewModel).where(
        ReviewModel.is_active.is_(True)
    ))
    return reviews.all()


@review_router.post(
    '/',
    response_model=ReviewSchema,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED
)
async def create_review(
    review: ReviewCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_buyer)
):
    """Создаёт отзыв и обновляет рейтинг товара."""

    product = await db.scalars(
        select(ProductModel).where(
            ProductModel.id == review.product_id,
            ProductModel.is_active.is_(True),
        )
    )
    product = product.first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Продукт не найден',
        )
    db_review = ReviewModel(
        product_id=product.id,
        user_id=current_user.id,
        comment=review.comment,
        grade=review.grade,
    )
    db.add(db_review)
    await db.flush()
    await update_product_rating(db, product_id=product.id)
    await db.commit()
    return db_review


@review_router.delete(
    '/{review_id}',
    status_code=status.HTTP_200_OK
)
async def delete_review(
    review_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user)
):
    """Деактивирует отзыв и обновляет рейтинг товара."""
    review = await db.scalars(select(ReviewModel).where(
        ReviewModel.id == review_id, ReviewModel.is_active.is_(True)
    ))
    review = review.first()
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Отзыв не найден'
        )
    if current_user.role != 'admin' and review.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Удалить отзыв может только его автор или администратор'
        )
    await db.execute(update(ReviewModel).where(
        ReviewModel.id == review_id
    ).values(is_active=False))
    await update_product_rating(db, product_id=review.product_id)
    await db.commit()
    return {'status': 'Успешно', 'message': 'Отзыв теперь неактивен'}
