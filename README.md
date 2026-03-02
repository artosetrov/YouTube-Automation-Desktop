# YouTube Automation — Multi-tenant Web Service

Веб-сервис для обработки YouTube-видео: транскрипт → Claude (исправление, перевод RU/EN, SEO) → сохранение SRT и метаданных в Google Drive → загрузка на YouTube. Мультипользовательский режим: Supabase (auth + БД), YouTube OAuth в браузере, очередь Celery.

## Требования

- Python 3.12+
- Node.js 20+
- Redis (для Celery)
- Supabase (проект + миграции)
- Google Cloud: OAuth client (Web) с redirect URI на backend

## Локальный запуск

### 1. Supabase

- Создайте проект в Supabase.
- Включите Email/Password и при необходимости Google OAuth для входа.
- Выполните миграции из `supabase/migrations/` (SQL Editor или CLI).

### 2. Backend

```bash
cd "YouTube Automation Desktop"
pip install -r backend/requirements.txt
# .env: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWT_SECRET,
#        GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, FRONTEND_URL, REDIS_URL, ANTHROPIC_API_KEY
PYTHONPATH=. python -m uvicorn backend.main:app --reload --port 8000
```

### 3. Celery worker

```bash
REDIS_URL=redis://localhost:6379/0 celery -A backend.worker worker --loglevel=info
```

### 4. Redis

```bash
redis-server
```

### 5. Frontend

```bash
cd frontend
npm install
# .env.local: NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
# Для прокси к backend локально NEXT_PUBLIC_API_URL не нужен
npm run dev
```

Откройте http://localhost:3000. Войдите или зарегистрируйтесь, укажите Anthropic API key и при необходимости папку Google Drive. Подключите YouTube через OAuth в настройках, затем запускайте обработку видео.

## Docker Compose

```bash
cp .env.example .env
# Заполните .env и при необходимости frontend/.env.local
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000

## Деплой

### Frontend (Vercel)

- Root Directory: `frontend`
- Env: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_API_URL` (URL backend на Railway)

### Backend + Worker (Railway)

- Два сервиса: один из образа по `backend/Dockerfile` (команда по умолчанию — uvicorn), второй — тот же образ с командой `celery -A backend.worker worker --loglevel=info`
- Добавьте Redis (плагин или свой образ)
- Env: `SUPABASE_*`, `GOOGLE_CLIENT_*`, `FRONTEND_URL`, `REDIS_URL`, `ANTHROPIC_API_KEY` (опционально, если ключ задаётся в настройках пользователя)

В Google Cloud Console для OAuth Web client укажите Authorized redirect URI: `https://<ваш-backend>/api/auth/youtube/callback`.
