# Smart Speaker Stand — демо-стенд курсовой работы

Многоконтейнерный веб-сервис «умная колонка с ИИ-агентом»: веб-интерфейс чата,
REST API, PostgreSQL, Redis и сервисы-заглушки LLM/TTS. Инфраструктура
развёртывания — Docker Compose + CI/CD на GitHub Actions (деплой на локальный
стенд через self-hosted runner).

## Структура

```
smart-speaker-stand/
├── docker-compose.yml        # композиция всех сервисов
├── nginx/nginx.conf          # обратный прокси (единая точка входа :80)
├── .env.example              # шаблон конфигурации
├── .github/workflows/deploy.yml
├── backend/                  # REST API (Python + FastAPI)
│   ├── Dockerfile
│   ├── app/
│   └── tests/                # pytest
├── frontend/                 # SPA (React + Vite), multi-stage сборка
│   ├── Dockerfile
│   └── src/
└── services/
    ├── llm/                  # стаб сервиса генерации ответа
    └── tts/                  # стаб сервиса синтеза речи (WAV)
```

## Локальный запуск (Docker)

```bash
cp .env.example .env        # при необходимости поменяйте DB_PASSWORD
docker compose up -d --build
# открыть http://localhost
```

Проверка статуса компонентов: `docker compose ps`, страница «Статус сервисов»
на фронте, либо `curl http://localhost/api/status`.

## Запуск backend без Docker (разработка)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt -r requirements-dev.txt
# SQLite по умолчанию, при отсутствии Redis/LLM/TTS — деградация без падения
uvicorn app.main:app --reload
```

Тесты: `pytest`. Линтер: `ruff check app tests`.

## Запуск frontend без Docker (разработка)

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173, /api проксируется на :8000
```

## CI/CD

Workflow `.github/workflows/deploy.yml`:

1. **test** — ruff + pytest (каждый push и PR);
2. **build** — сборка и публикация 4 образов в ghcr.io с тегами
   `v<run_number>` и `latest`;
3. **deploy** — на self-hosted runner: `docker compose pull && up -d`.

### Настройка под себя

1. Создайте репозиторий на GitHub и запушьте проект.
2. Замените `ghcr.io/example/smart-speaker-stand` на путь вашего репозитория
   во всех `image:` в `docker-compose.yml`.
3. На ноутбуке-стенде: установите Docker, добавьте self-hosted runner
   (Settings → Actions → Runners → New self-hosted runner, метки
   `self-hosted, laptop`), авторизуйтесь в ghcr.io:
   `docker login ghcr.io -u <user>` (пароль — fine-grained token с правом
   чтения packages).
4. В настройках репозитория создайте переменную `DEPLOY_DIR` — путь к каталогу
   развёртывания (где лежит docker-compose.yml и .env).
5. Скопируйте `.env.example` в `.env` в каталоге развёртывания.

### Откат версии

Каждая сборка получает тег `vN`. Откат отдельного сервиса — указать его тег:

```bash
# в .env или переменной окружения
BACKEND_TAG=v15        # см. docker-compose.yml: ${BACKEND_TAG:-${TAG:-latest}}
docker compose up -d backend
```

Полный откат — задать `TAG=v15` и `docker compose up -d`.

## Замена стабов на реальные сервисы

- **LLM**: поднять Ollama, заменить в compose секцию llm
  (`image: ollama/ollama`, том под модели, эндпоинт `/api/generate`) и
  поправить `LLMService` в backend.
- **TTS**: аналогично для Silero/Piper (контракт: `POST /synthesize` → WAV).
Контракты стабов совпадают с контрактами целевых сервисов, поэтому
инфраструктура и конвейер не меняются.
