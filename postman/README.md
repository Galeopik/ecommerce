# Коллекция Postman

Импортируйте `ecommerce.postman_collection.json` в Postman. По умолчанию API доступен по адресу `http://localhost:8000`. Если адрес отличается, измените переменную коллекции `baseUrl`.

## Запуск запросов

1. Запустите PostgreSQL и приложение. Compose применяет миграции Alembic перед запуском API. Затем укажите уникальные адреса в переменных `buyerEmail`, `sellerEmail` и `adminEmail`. Для полного прогона используйте базу без тестовых записей.
2. Создайте администратора через команду `docker compose exec -e ADMIN_EMAIL=admin@example.com -e ADMIN_PASSWORD='change-this-password' web python -m app.seed_admin`. Укажите те же данные в `adminEmail` и `adminPassword`. Затем выполните запросы папки **Users**: зарегистрируйте покупателя и продавца и войдите под всеми тремя ролями. Запросы сохранят токены в `accessToken`, `sellerToken` и `adminToken`.
3. Выполняйте остальные папки по порядку. Создание категории и товара сохраняет их ID для последующих запросов. Checkout требует товар в корзине, достаточный остаток на складе и настроенную интеграцию YooKassa.
4. Папка **Cleanup** удаляет созданные тестовые записи. Отключите её в Postman Runner, если хотите сохранить данные.

Запросы создания и обновления товара используют `application/x-www-form-urlencoded`, как ожидает `ProductCreate.as_form`. Webhook проверяет IP отправителя, поэтому локальный вызов обычно получает ожидаемый ответ `403`.

Коллекция содержит проверки ожидаемых HTTP-кодов. Запрос создания отзыва сохраняет `reviewId`, а checkout — `orderId` для последующих запросов.

## Если сервер возвращает 500 с `getaddrinfo failed`

Это ошибка разрешения имени хоста базы данных: приложение не может найти сервер PostgreSQL. В текущем `.env` задан адрес `db`, который разрешается внутри сети Docker Compose. Если запускаете FastAPI непосредственно на компьютере, запустите базу командой `docker compose up -d db` и задайте для локального приложения `DATABASE_URL=postgresql+asyncpg://ecommerce_user:password@localhost:5432/ecommerce_db`. Если запускаете и приложение, и базу через Compose, оставьте хост `db` и запустите `docker compose up --build`. Ошибка `relation "users" does not exist` означает, что миграции не были применены; теперь Compose запускает `alembic upgrade head` перед API.
