from decimal import Decimal  # Точная работа с деньгами (избегаем float-ошибок)
from typing import Any
from uuid import uuid4  # Для уникального idempotence_key (предотвращает дубли платежей)

from anyio import to_thread  # Для запуска синхронного кода в async (FastAPI)
from yookassa import Configuration, Payment  # библиотека YooKassa
from yookassa.domain.response import PaymentResponse

from app.config import (  # Импорт настроек
    YOOKASSA_RETURN_URL,
    YOOKASSA_SECRET_KEY,
    YOOKASSA_SHOP_ID,
)


async def create_yookassa_payment(
    order_id: int,
    amount: Decimal,
    user_email: str,
    description: str
) -> dict[str, Any]:
    # 1. Проверка настроек (fallback на ошибку)
    if not YOOKASSA_SHOP_ID or not YOOKASSA_SECRET_KEY:
        raise RuntimeError(
            'Задайте YOOKASSA_SHOP_ID и YOOKASSA_SECRET_KEY в .env'
        )

    # 2. Глобальная настройка SDK (Basic Auth под капотом)
    Configuration.account_id = YOOKASSA_SHOP_ID
    Configuration.secret_key = YOOKASSA_SECRET_KEY

    # 3. ФОРМИРОВАНИЕ PAYLOAD — ГЛАВНАЯ ЧАСТЬ!
    # Это JSON для POST /v3/payments.
    payload = {
        'amount': {
            'value': f'{amount:.2f}',
            'currency': 'RUB'
        },
        'confirmation': {
            'type': 'redirect',
            'return_url': YOOKASSA_RETURN_URL
        },
        'capture': True,  # Авто-списание денег после авторизации
        'description': description,
        'metadata': {
            'order_id': order_id
        },
        'receipt': {
            'customer': {
                'email': user_email
            },
            'items': [
                {
                    'description': description[:128],  # Макс. 128 символов!
                    'quantity': '1.00',
                    'amount': {
                        'value': f'{amount:.2f}',
                        'currency': 'RUB'
                    },
                    'vat_code': 1,  # НДС: 1=без НДС (0%), 2=0%, 3=10%, 4=20%, 5=расчетный, 6=спецрежим
                    'payment_mode': 'full_prepayment',
                    'payment_subject': 'commodity'
                }
            ]
        }
    }

    # 4. Вспомогательная синхронная функция для создания платежа
    def _request() -> PaymentResponse:
        # Payment.create(payload, idempotence_key) — POST запрос к API YooKassa
        # uuid4(): уникальный ключ
        return Payment.create(payload, str(uuid4()))

    # 5. Вызов в thread (библиотека YooKassa синхронная, а FastAPI ассинхронный)
    payment: PaymentResponse = await to_thread.run_sync(_request)

    # 6. Извлечение URL для оплаты
    confirmation_url = getattr(payment.confirmation, 'confirmation_url', None)

    # 7. Возврат данных для фронта/БД
    return {
        'id': payment.id,
        'status': payment.status,
        'confirmation_url': confirmation_url
    }
