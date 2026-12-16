from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import Form
from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    """Схема создания и изменения товара."""
    name: Annotated[str, Field(
        min_length=3,
        max_length=100,
        description='Название товара (3-100 символов)'
    )]
    description: Annotated[str | None, Field(
        None,
        max_length=500,
        description='Описание товара (до 500 символов)'
    )]
    price: Annotated[Decimal, Field(
        gt=0,
        description='Цена товара (больше 0)',
        decimal_places=2
    )]
    stock: Annotated[int, Field(
        ge=0,
        description='Количество товара на складе (0 или больше)'
    )]
    category_id: Annotated[int, Field(
        description='ID категории, к которой относится товар'
    )]

    @classmethod
    def as_form(
        cls,
        name: Annotated[str, Form(...)],
        price: Annotated[Decimal, Form(...)],
        stock: Annotated[int, Form(...)],
        category_id: Annotated[int, Form(...)],
        description: Annotated[str | None, Form()] = None,
    ) -> 'ProductCreate':
        """Создаёт схему товара из полей формы."""
        return cls(
            name=name,
            description=description,
            price=price,
            stock=stock,
            category_id=category_id,
        )


class Product(ProductCreate):
    """Схема товара в ответе API."""
    id: Annotated[int, Field(
        description='Уникальный идентификатор товара'
    )]
    is_active: Annotated[bool, Field(
        description='Активность товара'
    )]
    rating: Annotated[float, Field(description='Рейтинг товара')]
    image_url: Annotated[
        str | None,
        Field(
            description='Ссылка на изображение',
        ),
    ]

    model_config = ConfigDict(from_attributes=True)


class ProductList(BaseModel):
    """Схема списка товаров с пагинацией."""
    items: Annotated[
        list[Product],
        Field(
            description='Товары для текущей страницы',
        ),
    ]
    total: Annotated[int, Field(ge=0, description='Общее количество товаров')]
    page: Annotated[int, Field(ge=1, description='Номер текущей страницы')]
    page_size: Annotated[
        int, Field(ge=1, description='Количество элементов на странице')
    ]


class ProductListFilter(BaseModel):
    """Параметры фильтрации и пагинации товаров."""
    page: Annotated[
        int, Field(ge=1, description='Номер текущей страницы')
    ] = 1
    page_size: Annotated[
        int,
        Field(
            ge=1,
            description='Количество элементов на странице',
        ),
    ] = 10
    category_id: Annotated[int | None, Field(
        None, description='ID категории для фильтрация'
    )]
    search: Annotated[
        str | None,
        Field(
            None,
            min_length=1,
            description='Поиск по названию товара',
        ),
    ]
    min_price: Annotated[float | None, Field(
        None, ge=0, description='Минимальная цена товара'
    )]
    max_price: Annotated[float | None, Field(
        None, ge=0, description='Максимальная цена товара'
    )]
    in_stock: Annotated[bool | None, Field(
        None, description='true — только товары в наличии'
    )]
    seller_id: Annotated[int | None, Field(
        None, description='ID продавца для фильтрации'
    )]
    created_at: Annotated[datetime | None, Field(
        None, description='Дата создания товара'
    )]
    updated_at: Annotated[datetime | None, Field(
        None, description='Дата последнего обновления товара'
    )]
