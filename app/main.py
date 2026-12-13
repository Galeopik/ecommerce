from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from loguru import logger

from app.routers.categories import categories_router
from app.routers.products import products_router
from app.routers.reviews import review_router
from app.routers.users import user_router
from app.routers.cart import cart_router
from app.routers.orders import order_router
from app.routers.payments import payment_router

logger.add(
    "info.log",
    format="Log: [{extra[log_id]}:{time} - {level} - {message}]",
    level="INFO",
    enqueue=True
)
app = FastAPI(title='Интернет-магазин')


@app.middleware("http")
async def log_middleware(request: Request, call_next):
    log_id = str(uuid4())
    with logger.contextualize(log_id=log_id):
        try:
            response = await call_next(request)
            if response.status_code in [401, 402, 403, 404]:
                logger.warning(f"Request to {request.url.path} failed")
            else:
                logger.info('Successfully accessed ' + request.url.path)
        except Exception as ex:
            logger.error(f"Request to {request.url.path} failed: {ex}")
            response = JSONResponse(content={"success": False}, status_code=500)
        return response

app.include_router(categories_router)
app.include_router(products_router)
app.include_router(user_router)
app.include_router(review_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(payment_router)

app.mount('/media', StaticFiles(directory='media'), name='media')


@app.get('/')
async def root():
    """Корневой маршрут."""
    return {'message': 'Добро пожаловать в интернет-магазин'}
