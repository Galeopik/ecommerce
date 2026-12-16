from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.db_depends import get_async_db
from app.models.cart_items import CartItem as CartItemModel
from app.models.products import Product as ProductModel
from app.models.users import User as UserModel
from app.schemas.cart import (
    Cart as CartSchema,
    CartItem as CartItemSchema,
    CartItemCreate,
    CartItemUpdate,
)

cart_router = APIRouter(prefix='/cart', tags=['cart'])


async def _ensure_product_available(db: AsyncSession, product_id: int) -> None:
    """Проверяет, что товар существует и доступен для покупки."""
    result = await db.scalars(select(ProductModel).where(
        ProductModel.id == product_id,
        ProductModel.is_active.is_(True)
    ))
    product = result.first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Product not found or inactive'
        )


async def _get_cart_item(
    db: AsyncSession, user_id: int, product_id: int
) -> CartItemModel | None:
    """Находит позицию корзины пользователя по товару."""
    result = await db.scalars(select(CartItemModel).options(
        selectinload(CartItemModel.product)).where(
            CartItemModel.user_id == user_id,
            CartItemModel.product_id == product_id
        ))
    return result.first()


@cart_router.get('/', response_model=CartSchema)
async def get_cart(
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Возвращает корзину текущего пользователя."""
    result = await db.scalars(
        select(CartItemModel)
        .options(selectinload(CartItemModel.product))
        .where(CartItemModel.user_id == current_user.id)
        .order_by(CartItemModel.id)
    )
    items = result.all()

    total_quantity = sum(item.quantity for item in items)
    price_items = (
        Decimal(item.quantity) *
        (
            item.product.price
            if item.product.price is not None
            else Decimal('0')
        )
        for item in items
    )
    total_price_decimal = sum(price_items, Decimal('0.00'))

    return CartSchema(
        user_id=current_user.id,
        items=items,
        total_quantity=total_quantity,
        total_price=total_price_decimal
    )


@cart_router.post(
    '/items',
    response_model=CartItemSchema,
    status_code=status.HTTP_201_CREATED
)
async def add_item_to_cart(
    payload: CartItemCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Добавляет товар в корзину или увеличивает его количество."""
    await _ensure_product_available(db, payload.product_id)

    cart_item = await _get_cart_item(db, current_user.id, payload.product_id)
    if cart_item:
        cart_item.quantity += payload.quantity
    else:
        cart_item = CartItemModel(
            user_id=current_user.id,
            product_id=payload.product_id,
            quantity=payload.quantity,
        )
        db.add(cart_item)

    await db.commit()
    updated_item = await _get_cart_item(
        db, current_user.id, payload.product_id
    )
    return updated_item


@cart_router.put('/items/{product_id}', response_model=CartItemSchema)
async def update_cart_item(
    product_id: int,
    payload: CartItemUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Изменяет количество товара в корзине."""
    await _ensure_product_available(db, product_id)

    cart_item = await _get_cart_item(db, current_user.id, product_id)
    if not cart_item:
        raise HTTPException(status_code=404, detail='Cart item not found')

    cart_item.quantity = payload.quantity
    await db.commit()
    updated_item = await _get_cart_item(db, current_user.id, product_id)
    return updated_item


@cart_router.delete(
    '/items/{product_id}', status_code=status.HTTP_204_NO_CONTENT
)
async def remove_item_from_cart(
    product_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Удаляет товар из корзины пользователя."""
    cart_item = await _get_cart_item(db, current_user.id, product_id)
    if not cart_item:
        raise HTTPException(status_code=404, detail='Cart item not found')

    await db.delete(cart_item)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@cart_router.delete('/', status_code=status.HTTP_204_NO_CONTENT)
async def clear_cart(
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_user),
):
    """Удаляет все товары из корзины пользователя."""
    await db.execute(delete(CartItemModel).where(
        CartItemModel.user_id == current_user.id
    ))
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
