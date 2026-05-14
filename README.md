# Beauty Ingredient Analyzer

REST-сервис на FastAPI для анализа состава косметики.

## Идея проекта

Пользователь может добавить косметический продукт и его состав. Приложение анализирует ингредиенты, находит потенциальные аллергены, раздражители, комедогенные компоненты и полезные активы. После этого сервис рассчитывает итоговый score от 0 до 100.

## Что реализовано

- FastAPI-приложение
- SQLite база данных
- SQLAlchemy ORM
- CRUD для косметических продуктов
- Справочник ингредиентов и их свойств
- Регистрация пользователей
- Вход по JWT-токену
- Защищённые эндпоинты
- Алгоритм анализа состава косметики
- Автоматические тесты через TestClient

## Основные таблицы

- `users` — пользователи
- `products` — косметические продукты
- `ingredients` — ингредиенты
- `ingredient_properties` — свойства ингредиентов
- `analysis_results` — сохранённые результаты анализа

## Бизнес-логика

Эндпоинт `/analyze` принимает строку состава косметики, разбивает её на ингредиенты, ищет известные ингредиенты в базе и рассчитывает рейтинг.

Пример формулы:

```text
score = 100
        - allergens_count * 10
        - irritants_count * 8
        - comedogenic_count * 7
        + useful_ingredients_count * 5
```

Результат ограничивается диапазоном от 0 до 100.

## Как запустить проект

1. Создать виртуальное окружение:

```bash
python -m venv venv
```

2. Активировать окружение:

```bash
# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

3. Установить зависимости:

```bash
pip install -r requirements.txt
```

4. Запустить приложение:

```bash
uvicorn app.main:app --reload
```

5. Открыть Swagger:

```text
http://127.0.0.1:8000/docs
```

## Примеры эндпоинтов

### Регистрация

```http
POST /auth/register
```

### Вход

```http
POST /auth/login
```

### Получить текущего пользователя

```http
GET /users/me
```

### Создать продукт

```http
POST /products
```

### Получить список продуктов

```http
GET /products
```

### Анализ состава без сохранения

```http
POST /analyze
```

Пример тела запроса:

```json
{
  "product_name": "Demo Serum",
  "ingredients_raw": "Aqua, Glycerin, Niacinamide, Alcohol Denat., Parfum"
}
```

### Анализ сохранённого продукта

```http
POST /products/{product_id}/analyze
```

## Как запустить тесты

```bash
pytest
```

## Как получить pylint.txt

```bash
pylint app > pylint.txt
```

## Автор

Анастасия Курчавенко
