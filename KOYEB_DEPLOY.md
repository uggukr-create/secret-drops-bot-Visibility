# Koyeb Free deploy

Koyeb подходит для этого бота, потому что у него есть бесплатный web service. Бот запускается как webhook-сервер через `webhook.py`, а не как бесконечный polling-процесс.

## 1. GitHub

1. Открой `https://github.com/new`.
2. Repository name: `secret-drops-bot`.
3. Visibility: `Private`.
4. Создай пустой репозиторий.
5. Загрузи файлы из этой папки.

Не загружай `.env`. Он уже добавлен в `.gitignore`, потому что там секреты.

## 2. Koyeb

1. Открой `https://app.koyeb.com`.
2. Создай аккаунт или войди.
3. Нажми `Create Service`.
4. Выбери GitHub repository `secret-drops-bot`.
5. Deployment method: Dockerfile.
6. Instance: `free`, если доступен.
7. Region: Frankfurt или ближайший доступный free region.
8. Port: `8080`.

## 3. Environment variables

В Koyeb добавь переменные:

```env
BOT_TOKEN=твой_новый_токен_бота
ADMIN_ID=
ADMIN_USERNAME=@ekaterinaekat
SUPABASE_URL=https://xtacovquwhtpyvspdpxb.supabase.co
SUPABASE_KEY=service_role_key_из_Supabase
CHANNEL_ID=https://t.me/+NerCmEZdjYFhZWYy
CHANNEL_LINK=https://t.me/+NerCmEZdjYFhZWYy
WEBHOOK_SECRET=любой_длинный_секрет_без_пробелов
WEBHOOK_BASE_URL=
```

`WEBHOOK_BASE_URL` оставь пустым на первом деплое, потому что публичный URL Koyeb появится только после создания сервиса.

## 4. Первый deploy

1. Нажми Deploy.
2. Дождись статуса `Healthy`.
3. Скопируй public URL сервиса, например:

```text
https://secret-drops-bot-yourname.koyeb.app
```

4. Открой:

```text
https://secret-drops-bot-yourname.koyeb.app/health
```

Должно быть:

```json
{"status":"ok"}
```

## 5. Включить Telegram webhook

1. Вернись в Koyeb service settings.
2. В `Environment variables` добавь:

```env
WEBHOOK_BASE_URL=https://secret-drops-bot-yourname.koyeb.app
```

3. Нажми redeploy.
4. После redeploy Telegram будет отправлять сообщения на Koyeb.

## 6. Важный момент

Перед проверкой webhook останови локальный `python bot.py`, иначе локальный polling и webhook будут конкурировать за Telegram updates.

## 7. Проверка

1. Открой Telegram bot.
2. Напиши `/start`.
3. Введи имя.
4. Введи email.
5. Убедись, что бот дал кнопку канала.
6. Проверь в Supabase таблицу `users`.
