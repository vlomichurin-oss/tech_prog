# Лабораторная работа 6 — REST API игры

Код построен по файлу `python-2.md`. Примеры из методички перенесены в текущую структуру проекта: пакет `labs.lab3` заменён на `lab04`, а `labs.lab6` — на `lab06`. Игровая логика предыдущих работ используется через `GameFacade`.

## Что показать на защите

| Что объяснить | Где открыть |
| --- | --- |
| Создание FastAPI, подключение маршрутов, Swagger и обработчиков | `lab06/app.py`, функция `create_app` |
| Проверка входных данных и имена полей в camelCase | `lab06/requests.py`, `CreateHeroRequest` |
| Формат ответа | `lab06/responses.py` |
| Преобразование игровых объектов в DTO | `lab06/mapper.py`, класс `ApiMapper` |
| Связь HTTP-запросов с игровой логикой | `lab06/service.py`, класс `GameApiService` |
| Методы HTTP API | `lab06/controllers/catalog.py`, `heroes.py`, `gameplay.py` |
| Коды и сообщения об ошибках | `lab06/handlers.py` и `lab06/api_error.py` |
| Тесты из методички | `tests/test_game_api.py` |

## Запуск

Из корня проекта:

```bash
python -m pip install -r requirements-test.txt
python -m uvicorn lab06.app:app --host 127.0.0.1 --port 8080
```

Откройте `http://127.0.0.1:8080/docs`. В Swagger сначала выполните `POST /api/v1/heroes` с телом `{"name":"Merlin","heroClassCode":"mage"}`. Затем можно выполнить `GET /api/v1/heroes/Merlin`, посмотреть каталог, купить предмет и отправить героя в экспедицию. При создании героя сервер вернёт статус `201` и заголовок `Location` со ссылкой на него.

Тесты запускаются из корня проекта командой:

```bash
python -m pytest -q
```

Тесты используют временный файл сохранения, поэтому не изменяют основное сохранение игры.
