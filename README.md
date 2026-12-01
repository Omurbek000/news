# Делимся мыслями

Учебная full-stack платформа для публикации постов, комментариев, избранного и личных сообщений.

## Стек

- Backend: Python 3.12, Django 6, Django REST Framework, SimpleJWT, drf-spectacular, SQLite
- Frontend: React 19, Vite 8, React Router 7, Axios

## Возможности

- Регистрация и вход по JWT (access/refresh, blacklist при logout)
- Посты: создание, черновики, изображения, поиск, фильтр по категориям, сортировка, пагинация
- Комментарии и ответы, лайки комментариев
- Избранное
- Личные сообщения: список диалогов, непрочитанные, история переписки, отметка о прочтении
- Профиль: редактирование данных, загрузка аватара
- Swagger/ReDoc и Django admin

## Структура

```text
news/
├── post/          # Django-проект
│   ├── blog/      # приложение с моделями и API
│   └── post/      # настройки, urls, wsgi/asgi
├── frontend/      # React + Vite
└── .github/       # CI
```

## Запуск

### Требования

- Python 3.12+
- Node.js 20.19+ или 22.12+
- npm

### Backend

```bash
cd post
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux/macOS

pip install -r requirements.txt
copy .env.example .env       # Windows
cp .env.example .env         # Linux/macOS

# укажите свой SECRET_KEY в .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8080
```

API: http://127.0.0.1:8080/api/

Swagger (только при `DEBUG=True`): http://127.0.0.1:8080/api/swagger/

### Frontend

```bash
cd frontend
npm install
copy .env.example .env       # Windows
cp .env.example .env         # Linux/macOS
npm run dev
```

Приложение: http://localhost:5173

## Переменные окружения

### post/.env

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `SECRET_KEY` | Секретный ключ Django | обязательна (в dev есть fallback) |
| `ALLOWED_HOSTS` | Список хостов через запятую | задаётся в prod |
| `CORS_ALLOWED_ORIGINS` | Разрешённые origin через запятую | `http://localhost:5173,http://127.0.0.1:5173` |

`manage.py` использует `post.settings.dev`, `wsgi.py`/`asgi.py` — `post.settings.prod`.
В production `SECRET_KEY` и `ALLOWED_HOSTS` обязательны.

### frontend/.env

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `VITE_API_URL` | Базовый URL API | `http://127.0.0.1:8080/api/` |

## Тесты и проверки

```bash
cd post
python manage.py test        # 68 тестов

cd ../frontend
npm run lint
npm run build
```

CI (GitHub Actions) выполняет `check`, проверку миграций и тесты бэкенда, а также lint и build фронтенда.

## API

- `/api/auth/` — регистрация, вход, logout, refresh, смена пароля
- `/api/users/` — публичный профиль и свой профиль
- `/api/posts/` — посты, свои посты, комментарии
- `/api/favorites/` — избранное
- `/api/messages/` — сообщения, диалоги, прочтение
- `/api/categories/` — категории
