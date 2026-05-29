# Что тебе нужно сделать

Бот уже собран в этой папке. Мне не хватает только твоих аккаунтов и секретных ключей.

## 1. Telegram BotFather

1. Открой Telegram.
2. Найди `@BotFather`.
3. Напиши `/newbot`.
4. Придумай имя бота, например `Secret Drops`.
5. Придумай username, например `secret_drops_shop_bot`.
6. Скопируй `BOT_TOKEN`.

## 2. Твой Telegram admin id

1. Открой `@userinfobot`.
2. Нажми Start.
3. Скопируй свой numeric ID.
4. Это будет `ADMIN_ID`.

## 3. Закрытый канал

1. Создай приватный Telegram-канал.
2. Назови его `🔐 Secret Drops | Взуття зі знижками`.
3. Создай invite link.
4. Это будет `CHANNEL_ID` или `CHANNEL_LINK`.

Бот не может подписать человека насильно. Он выдаёт кнопку `🔐 Вступити в канал`, человек нажимает и вступает сам.

## 4. Supabase

1. Открой `https://supabase.com`.
2. Создай бесплатный project.
3. Открой SQL Editor.
4. Выполни SQL из файла `supabase_schema.sql`.
5. Скопируй `SUPABASE_URL`.
6. Скопируй `SUPABASE_KEY` — publishable key или legacy anon key.

## 5. Бесплатный хостинг

Рекомендую Koyeb Free Web Service для webhook-режима: проще, чем Google Cloud Run, и подходит для маленького Telegram-бота.

Подробно: `KOYEB_DEPLOY.md`.

## 6. Переменные, которые нужно вставить на хостинге

```env
BOT_TOKEN=
ADMIN_ID=
ADMIN_USERNAME=
SUPABASE_URL=
SUPABASE_KEY=
CHANNEL_ID=
CHANNEL_LINK=
WEBHOOK_BASE_URL=
WEBHOOK_SECRET=
```

## 7. Как проверить

1. После деплоя открой `https://твой-url/health`.
2. Если видишь `{"status":"ok"}`, бот жив.
3. Напиши боту `/start`.
4. Введи имя.
5. Введи email.
6. Проверь Supabase table `users`.
7. От своего админ-аккаунта проверь:

```text
/список
/промокод TEST10
/експорт
```
