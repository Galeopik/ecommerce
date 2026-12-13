from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import Form
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CategoryCreate(BaseModel):
    """
    Модель для создания и обновления категории.
    Используется в POST и PUT запросах.
    """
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
    """
    Модель для ответа с данными категории.
    Используется в GET-запросах.
    """
    id: Annotated[int, Field(
        description='Уникальный идентификатор категории'
    )]
    is_active: Annotated[bool, Field(
        description='Активность категории'
    )]

    model_config = ConfigDict(from_attributes=True)


class ProductCreate(BaseModel):
    """
    Модель для создания и обновления товара.
    Используется в POST и PUT запросах.
    """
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
        return cls(
            name=name,
            description=description,
            price=price,
            stock=stock,
            category_id=category_id,
        )


class Product(ProductCreate):
    """
    Модель для ответа с данными товара.
    Используется в GET-запросах.
    """
    id: Annotated[int, Field(
        description='Уникальный идентификатор товара'
    )]
    is_active: Annotated[bool, Field(
        description='Активность товара'
    )]
    rating: Annotated[float, Field(description='Рейтинг товара')]
    image_url: Annotated[str | None, Field(description='Ссылка на изображение')]

    model_config = ConfigDict(from_attributes=True)


class ProductList(BaseModel):
    items: list[Product] = Field(description='Товары для текущей страницы')
    total: int = Field(ge=0, description='Общее количество товаров')
    page: int = Field(ge=1, description='Номер текущей страницы')
    page_size: int = Field(ge=1,
                           description='Количество элементов на странице')


class ProductListFilter(BaseModel):
    """Список пагинации для товаров."""
    page: int = Field(ge=1, description='Номер текущей страницы')
    page_size: int = Field(ge=1,
                           description='Количество элементов на странице')
    category_id: int | None = Field(
        None, description='ID категории для фильтрация'
    )
    search: str | None = Field(None, min_length=1,
                               description='Поиск по названию товара')
    min_price: float | None = Field(
        None, ge=0, description='Минимальная цена товара'
    )
    max_price: float | None = Field(
        None, ge=0, description='Максимальная цена товара'
    )
    in_stock: bool | None = Field(
        None, description='true — только товары в наличии'
    )
    seller_id: int | None = Field(
        None, description='ID продавца для фильтрации'
    )
    created_at: datetime | None = Field(
        None, description='Дата создания товара'
    )
    updated_at: datetime | None = Field(
        None, description='Дата последнего обновления товара'
    )


class UserCreate(BaseModel):
    email: EmailStr = Field(description='Email пользователя')
    password: str = Field(min_length=8,
                          description='Пароль (минимум 8 символов)')
    role: str = Field(default='buyer', pattern='^(buyer|seller|admin)$',
                      description='Роль: buyer или seller')


class User(BaseModel):
    id: int
    email: EmailStr
    is_active: bool
    role: str
    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ReviewCreate(BaseModel):
    product_id: Annotated[int, Field(description='Ключ продукта')]
    comment: Annotated[str | None, Field(None, description='Комментарий')]
    grade: Annotated[int, Field(ge=1, le=5)]


class ReviewSchema(ReviewCreate):
    id: Annotated[int, Field(description='Ключ отзыва')]
    user_id: Annotated[int, Field(description='Ключ пользователя')]
    comment_date: Annotated[datetime, Field(description='Дата отзыва')]
    is_active: Annotated[bool, Field(description='Активен ли комментарий')]


class CartItemBase(BaseModel):
    product_id: int = Field(description='ID товара')
    quantity: int = Field(ge=1, description='Количество товара')


class CartItemCreate(CartItemBase):
    """Модель для добавления нового товара в корзину."""
    pass


class CartItemUpdate(BaseModel):
    """Модель для обновления количества товара в корзине."""
    quantity: int = Field(ge=1, description='Новое количество товара')


class CartItem(BaseModel):
    """Товар в корзине с данными продукта."""
    id: int = Field(description='ID позиции корзины')
    quantity: int = Field(ge=1, description='Количество товара')
    product: Product = Field(description='Информация о товаре')

    model_config = ConfigDict(from_attributes=True)


class Cart(BaseModel):
    """Полная информация о корзине пользователя."""
    user_id: int = Field(description='ID пользователя')
    items: list[CartItem] = Field(default_factory=list,
                                  description='Содержимое корзины')
    total_quantity: int = Field(ge=0,
                                description='Общее количество товаров')
    total_price: Decimal = Field(ge=0,
                                 description='Общая стоимость товаров')

    model_config = ConfigDict(from_attributes=True)


class OrderItem(BaseModel):
    id: int = Field(description='ID позиции заказа')
    product_id: int = Field(description='ID товара')
    quantity: int = Field(ge=1, description='Количество')
    unit_price: Decimal = Field(
        ge=0,
        description='Цена за единицу на момент покупки'
    )
    total_price: Decimal = Field(ge=0, description='Сумма по позиции')
    product: Product | None = Field(None,
                                    description='Полная информация о товаре')

    model_config = ConfigDict(from_attributes=True)


class Order(BaseModel):
    id: int = Field(description='ID заказа')
    user_id: int = Field(description='ID пользователя')
    status: str = Field(description='Текущий статус заказа')
    total_amount: Decimal = Field(ge=0, description='Общая стоимость')
    created_at: datetime = Field(description='Когда заказ был создан')
    updated_at: datetime | None = Field(
        None,
        description='Когда последний раз обновлялся')
    items: list[OrderItem] = Field(default_factory=list,
                                   description='Список позиций')

    model_config = ConfigDict(from_attributes=True)


class OrderList(BaseModel):
    items: list[Order] = Field(description='Заказы на текущей странице')
    total: int = Field(ge=0, description='Общее количество заказов')
    page: int = Field(ge=1, description='Текущая страница')
    page_size: int = Field(ge=1, description='Размер страницы')

    model_config = ConfigDict(from_attributes=True)


class OrderCheckoutResponse(BaseModel):
    order: Order = Field(description='Созданный заказ')
    confirmation_url: str | None = Field(
        None,
        description='URL для перехода на оплату в YooKassa'
    )
