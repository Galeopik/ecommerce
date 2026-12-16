from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from .products import Product


class OrderItem(BaseModel):
    """Схема позиции заказа."""
    id: Annotated[int, Field(description='ID позиции заказа')]
    product_id: Annotated[int, Field(description='ID товара')]
    quantity: Annotated[int, Field(ge=1, description='Количество')]
    unit_price: Annotated[Decimal, Field(
        ge=0, description='Цена за единицу на момент покупки'
    )]
    total_price: Annotated[
        Decimal,
        Field(
            ge=0,
            description='Сумма по позиции',
        ),
    ]
    product: Annotated[Product | None, Field(
        None, description='Полная информация о товаре'
    )]

    model_config = ConfigDict(from_attributes=True)


class Order(BaseModel):
    """Схема заказа."""
    id: Annotated[int, Field(description='ID заказа')]
    user_id: Annotated[int, Field(description='ID пользователя')]
    status: Annotated[str, Field(description='Текущий статус заказа')]
    total_amount: Annotated[
        Decimal,
        Field(
            ge=0,
            description='Общая стоимость',
        ),
    ]
    created_at: Annotated[
        datetime,
        Field(
            description='Когда заказ был создан',
        ),
    ]
    updated_at: Annotated[datetime | None, Field(
        None, description='Когда последний раз обновлялся'
    )]
    items: Annotated[list[OrderItem], Field(
        default_factory=list, description='Список позиций'
    )]

    model_config = ConfigDict(from_attributes=True)


class OrderList(BaseModel):
    """Схема списка заказов с пагинацией."""
    items: Annotated[
        list[Order],
        Field(
            description='Заказы на текущей странице',
        ),
    ]
    total: Annotated[int, Field(ge=0, description='Общее количество заказов')]
    page: Annotated[int, Field(ge=1, description='Текущая страница')]
    page_size: Annotated[int, Field(ge=1, description='Размер страницы')]

    model_config = ConfigDict(from_attributes=True)


class OrderCheckoutResponse(BaseModel):
    """Схема ответа при оформлении заказа."""
    order: Annotated[Order, Field(description='Созданный заказ')]
    confirmation_url: Annotated[str | None, Field(
        None, description='URL для перехода на оплату в YooKassa'
    )]
