# my-fastapi-project

Два микросервиса на FastAPI:
- `todo-app` — CRUD для задач (SQLite)
- `shorturl-app` — сокращение URL + редирект + статистика (SQLite)

У обоих есть Swagger UI: `/docs`.

## Локальный запуск (без Docker)

### ToDo
```bash
cd todo_app
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### SHORTURL
```bash
cd shorturl_app
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

## Docker: сборка и запуск (с именованными томами)

### Создание томов

```
docker volume create todo_data
docker volume create shorturl_data
```

### Сборка образов

```
docker build -t <имя_пользователя>/todo-service:latest todo_app/
docker build -t <имя_пользователя>/shorturl-service:latest shorturl_app/
```

### Пуш образа

```
docker build -t <имя_пользователя>/todo-service:latest todo_app/
docker build -t <имя_пользователя>/shorturl-service:latest shorturl_app/
```

### Запуск через docker (в данном случае уже из dockerhub)

```
docker run -d -p 8000:80 -v <имя_пользователя>/todo_data:/app/data todo-service:latest
docker run -d -p 8001:80 -v <имя_пользователя>/shorturl_data:/app/data shorturl-service:latest
```

Мой образ с именем пользователя - perfectvint. Код выше приведен для примера.  

Все тесты были проведены успешно. После удаления контейнера и его пересоздания данные не терялись, благодаря использованию volume.

![img.png](img.png)

![img_1.png](img_1.png)

Для краткости ограничусь двумя скриншотами. Результат можно проверить самостоятельно.


