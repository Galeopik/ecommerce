from pathlib import Path
import uuid
from fastapi import (
    APIRouter, Depends, HTTPException, status, UploadFile, File, Form
)
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_seller
from app.db_depends import get_async_db
from app.models.categories import Category as CategoryModel
from app.models.products import Product as ProductModel
from app.models.reviews import Reviews as ReviewModel
from app.models.users import User as UserModel
from app.schemas.products import (
    Product as ProductSchema,
    ProductList,
    ProductListFilter,
    ProductCreate,
)
from app.schemas.reviews import ReviewSchema


BASE_DIR = Path(__file__).resolve().parent.parent.parent
MEDIA_ROOT = BASE_DIR / 'media' / 'products'
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/webp'}
MAX_IMAGE_SIZE = 2 * 1024 * 1024


async def save_product_image(file: UploadFile) -> str:
    """Сохраняет изображение товара и возвращает относительный URL."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Only JPG, PNG or WebP images are allowed'
        )
    content = await file.read()
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, 'Image is too large')
    extension = Path(file.filename or '').suffix.lower() or '.jpg'
    file_name = f'{uuid.uuid4()}{extension}'
    file_path = MEDIA_ROOT / file_name
    file_path.write_bytes(content)
    return f'/media/products/{file_name}'


def remove_product_image(url: str | None) -> None:
    """Удаляет файл изображения, если он существует."""
    if not url:
        return
    relative_path = url.lstrip('/')
    file_path = BASE_DIR / relative_path
    if file_path.exists():
        file_path.unlink()


products_router = APIRouter(
    prefix='/products',
    tags=['products'],
)


@products_router.get(
    '/',
    response_model=ProductList,
    status_code=status.HTTP_200_OK
)
async def get_all_products(
    request: ProductListFilter = Depends(),
    db: AsyncSession = Depends(get_async_db)
):
    """Возвращает страницу товаров с учётом заданных фильтров."""
    if (
        request.min_price is not None
        and request.max_price is not None
        and request.min_price > request.max_price
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='min_price не может быть больше max_price',
        )

    filters = [ProductModel.is_active.is_(True)]

    if request.category_id is not None:
        filters.append(ProductModel.category_id == request.category_id)
    if request.min_price is not None:
        filters.append(ProductModel.price >= request.min_price)
    if request.max_price is not None:
        filters.append(ProductModel.price <= request.max_price)
    if request.in_stock is not None:
        filters.append(
            ProductModel.stock > 0
            if request.in_stock
            else ProductModel.stock == 0
        )
    if request.seller_id is not None:
        filters.append(ProductModel.seller_id == request.seller_id)
    if request.created_at is not None:
        filters.append(ProductModel.created_at == request.created_at)
    if request.updated_at is not None:
        filters.append(ProductModel.updated_at == request.updated_at)

    total_stmt = select(func.count()).select_from(ProductModel).where(
        *filters
    )
    rank_col = None
    if request.search:
        search_value = request.search.strip()
        if search_value:
            ts_query = func.websearch_to_tsquery('english', search_value)
            filters.append(ProductModel.tsv.op('@@')(ts_query))
            rank_col = func.ts_rank_cd(
                ProductModel.tsv, ts_query
            ).label('rank')
            total_stmt = select(func.count()).select_from(ProductModel).where(
                *filters
            )
    total = await db.scalar(total_stmt) or 0
    if rank_col is not None:
        product_stmt = (
            select(ProductModel)
            .where(*filters)
            .order_by(rank_col.desc(), ProductModel.id)
            .offset((request.page - 1) * request.page_size)
            .limit(request.page_size)
        )
        result = await db.execute(product_stmt)
        rows = result.all()
        items = [row[0] for row in rows]
    else:
        product_stmt = (
            select(ProductModel)
            .where(*filters)
            .order_by(ProductModel.id)
            .offset((request.page - 1) * request.page_size)
            .limit(request.page_size)
        )
        items = (await db.scalars(product_stmt)).all()
    return {
        'items': items,
        'total': total,
        'page': request.page,
        'page_size': request.page_size
    }


@products_router.post(
    '/',
    response_model=ProductSchema,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED
)
async def create_product(
    product: ProductCreate = Depends(ProductCreate.as_form),
    image: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_seller)
):
    """Создаёт товар и сохраняет его изображение, если оно передано."""
    category = await db.scalars(select(CategoryModel).where(
        CategoryModel.id == product.category_id,
        CategoryModel.is_active.is_(True)
    ))
    category = category.first()
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Категория не найдена'
        )
    image_url = await save_product_image(image) if image else None
    db_product = ProductModel(
        **product.model_dump(),
        seller_id=current_user.id,
        image_url=image_url
    )
    db.add(db_product)
    await db.commit()
    await db.refresh(db_product)
    return db_product


@products_router.get(
    '/category/{category_id}',
    response_model=list[ProductSchema],
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK
)
async def get_products_by_category(
    category_id: int,
    db: AsyncSession = Depends(get_async_db)
):
    """Возвращает активные товары выбранной категории."""
    category = await db.scalars(select(CategoryModel).where(
        CategoryModel.id == category_id,
        CategoryModel.is_active.is_(True)
    ))
    category = category.first()
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Категория не найдена'
        )
    result = await db.scalars(select(ProductModel).where(
        ProductModel.category_id == category_id,
        ProductModel.is_active.is_(True)
    ))
    return result.all()


@products_router.get(
    '/{product_id}',
    response_model=ProductSchema,
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK
)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_async_db)
):
    """Возвращает данные активного товара по его идентификатору."""
    product = await db.scalars(select(ProductModel).where(
        ProductModel.id == product_id,
        ProductModel.is_active.is_(True)
    ))
    product = product.first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Продукт не найден'
        )
    category_by_product = await db.scalars(select(CategoryModel).where(
        CategoryModel.id == product.category_id,
        CategoryModel.is_active.is_(True)
    ))
    category_by_product = category_by_product.first()
    if category_by_product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Категория не найдена'
        )
    return product


@products_router.put(
    '/{product_id}',
    response_model=ProductSchema,
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK
)
async def update_product(
    product_id: int,
    product: ProductCreate = Depends(ProductCreate.as_form),
    image: UploadFile = File(None),
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_seller)
):
    """Обновляет товар и при необходимости заменяет его изображение."""
    product_db = await db.scalars(select(ProductModel).where(
        ProductModel.id == product_id,
        ProductModel.is_active.is_(True)
    ))
    product_db = product_db.first()
    if product_db is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Продукт не найден'
        )

    if product_db.seller_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Вы можете изменять только свои продукты'
        )

    category_by_product = await db.scalars(select(CategoryModel).where(
        CategoryModel.id == product.category_id,
        CategoryModel.is_active.is_(True)
    ))
    category_by_product = category_by_product.first()
    if category_by_product is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Категория не найдена'
        )

    await db.execute(update(ProductModel).where(
        ProductModel.id == product_id
    ).values(**product.model_dump()))

    if image:
        remove_product_image(product_db.image_url)
        product_db.image_url = await save_product_image(image)

    await db.commit()
    await db.refresh(product_db)
    return product_db


@products_router.delete(
    '/{product_id}',
    status_code=status.HTTP_200_OK
)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_seller)
):
    """Деактивирует товар и удаляет связанное изображение."""
    product_db = await db.scalars(select(ProductModel).where(
        ProductModel.id == product_id,
        ProductModel.is_active.is_(True)
    ))
    product_db = product_db.first()
    if product_db is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Продукт не найден'
        )

    if product_db.seller_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Вы можете удалять только свои продукты'
        )
    remove_product_image(product_db.image_url)
    product_db.image_url = None
    product_db.is_active = False
    await db.commit()
    await db.refresh(product_db)
    return {'status': 'Успешно', 'message': 'Продукт удален'}


@products_router.get(
    '/{product_id}/reviews',
    response_model=list[ReviewSchema],
    response_model_exclude_none=True,
    status_code=status.HTTP_200_OK
)
async def get_review(
    product_id: int,
    db: AsyncSession = Depends(get_async_db)
):
    """Возвращает активные отзывы о товаре."""
    product = await db.scalars(select(ProductModel).where(
        ProductModel.id == product_id,
        ProductModel.is_active.is_(True)
    ))
    product = product.first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Отзыв не найден'
        )
    reviews = await db.scalars(select(ReviewModel).where(
        ReviewModel.product_id == product_id,
        ReviewModel.is_active.is_(True)
    ))
    return reviews.all()
