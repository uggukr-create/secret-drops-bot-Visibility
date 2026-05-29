# Бесплатный деплой Secret Drops Bot

Supabase хранит базу данных, но не запускает Python-файлы бота. Для бесплатного запуска нужен webhook-хостинг: Telegram будет отправлять HTTPS-запросы на URL бота, а бот будет отвечать только когда есть событие.

## Рекомендуемый бесплатный стек

- Telegram `@BotFather` — бесплатно, выдаёт `BOT_TOKEN`.
- Supabase Free — бесплатно для маленькой базы клиентов.
- Koyeb Free Web Service — один бесплатный web service, если free instance доступен в аккаунте.
- Google Cloud Run Free Tier — бесплатно при малом трафике в рамках monthly free quota, но нужен billing account и лимиты/alerts.
- GitHub private repository — бесплатно для приватного репозитория.

Если не хочешь Google Cloud, можно попробовать Koyeb Free Web Service, но free-сервисы могут засыпать после простоя. Для Telegram webhook это обычно терпимо на тесте, но первый ответ после сна может быть с задержкой.

## Что открыть

1. `@BotFather` в Telegram.
2. `@userinfobot` или `@RawDataBot` в Telegram.
3. `supabase.com`.
4. `github.com`.
5. `cloud.google.com/run` для Google Cloud Run.

## Переменные окружения

Добавь на хостинге:

```env
BOT_TOKEN=токен_из_BotFather
ADMIN_ID=твой_telegram_id
SUPABASE_URL=https://project-id.supabase.co
SUPABASE_KEY=publishable_или_anon_key
CHANNEL_ID=https://t.me/+invite_link
WEBHOOK_BASE_URL=https://url-твоего-сервиса
WEBHOOK_SECRET=любой_длинный_секрет_без_пробелов
```

`WEBHOOK_BASE_URL` станет известен после первого деплоя. После того как вставишь его в variables, сделай redeploy.

## Supabase бесплатно

1. Зарегистрируйся на `supabase.com`.
2. Создай новый project.
3. Сохрани database password в менеджере паролей.
4. Открой `Connect` или `Integrations` -> `Data API` и скопируй URL.
5. Открой `Settings` -> `API Keys` и скопируй `publishable` key.
6. В `SQL Editor` выполни SQL из `supabase_schema.sql`.

## Koyeb Free

Для этого проекта Koyeb проще. Смотри пошаговый файл `KOYEB_DEPLOY.md`.

## Google Cloud Run бесплатно

1. Создай Google Cloud account.
2. Включи billing account, поставь budget alert на минимальную сумму.
3. Открой Cloud Run.
4. Создай service из GitHub repository или из Dockerfile.
5. Укажи Dockerfile из этого проекта.
6. Разреши unauthenticated invocations, иначе Telegram не сможет отправлять webhook.
7. Добавь переменные окружения.
8. После первого деплоя скопируй public service URL.
9. Добавь его как `WEBHOOK_BASE_URL`.
10. Сделай redeploy.

## Koyeb Free как альтернатива

1. Создай аккаунт на `koyeb.com`.
2. Создай Web Service из GitHub.
3. Выбери Dockerfile deployment.
4. Выбери free instance, если доступен.
5. Добавь переменные окружения.
6. В `WEBHOOK_BASE_URL` можно указать публичный URL сервиса.

## Как тестировать

1. Локально проверь тесты:

```bash
python3 -m unittest discover -s tests
```

2. Локально можно запускать polling:

```bash
python bot.py
```

3. На хостинге проверь `/health`:

```text
https://твой-url/health
```

Должно вернуть:

```json
{"status":"ok"}
```

4. Открой своего Telegram-бота и отправь `/start`.
5. Введи имя и email.
6. Проверь таблицу `users` в Supabase.
7. От своего админ-аккаунта проверь `/список`, `/промокод TEST10`, `/експорт`.

## Важное про бесплатность

Полностью бесплатный production без ограничений почти никто уже не даёт. Самый честный вариант: Supabase Free + Cloud Run Free Tier + бюджетный лимит/alert. Для маленького бота это обычно остаётся в нуле, но за лимитами нужно следить.
