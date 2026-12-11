# Callfilter парсер

Сбор данных о номерах с сайта callfilter.app.

## Расположение

- **Запуск парсера**: `cd app && scrapy crawl callfilter_spider`.

## Запуск

- **Локально**
  1. Клонировать/скачать репозиторий в нужную директорию.
  2. Создать и активировать виртуальное окружение (рекомендуется):
     - `python -m venv .venv`
     - Windows: `.\.venv\Scripts\activate`
  3. Установить зависимости:
     - `pip install -r requirements.txt`
  4. Создать файл окружения `.env` в корне проекта (см. раздел «Конфигурация»).
  5. Заменить файл `input.txt` на файл с необходимыми для парсинга номерами.
  6. Запустить паук Scrapy:
     - `cd app && scrapy crawl callfilter_spider`

При запуске:
- запускается паук Scrapy `callfilter_spider`;
- данные сохраняются в `./data/callfilter_YYYY.MM.DD.json`;
- для конвертации JSON в Excel-файл можно использовать `app/converter.py`.

Для конвертации JSON в Excel:
- из корня проекта: `python app/converter.py` (требует редактирования файла для указания входного и выходного файлов)

## Конфигурация

Конфигурация осуществляется через файл `.env` в корне проекта. Основные переменные:

```env
# Прокси для запросов (опционально)
ROTATING_PROXY_LIST_PATH=""
ROTATING_PROXY_LIST_X_KEY=""
```

Использование:
- `ROTATING_PROXY_LIST_PATH` — путь к файлу со списком прокси для ротации.
- `ROTATING_PROXY_LIST_X_KEY` — ключ для доступа к прокси-листу (если требуется).



## Поток данных и структура файлов

### 1. Паук `callfilter_spider`

Файл: `app/callfilter/spiders/callfilter.py`

Основная логика:
- читает список телефонных номеров из входного файла;
- для каждого номера формирует URL страницы:
  - `https://callfilter.app/{phone}`;
- отправляет запрос на страницу номера;
- извлекает категории и оценки из HTML‑разметки;
- формирует `CallfilterItem` с данными по номеру;
- сохраняет результаты в JSON через механизм FEEDS.
- формирует `CallfilterItem` с полями:
  - `phone` — телефонный номер;
  - `others` — количество обращений, классифицированных как «другое»;
  - `collectors` — количество жалоб, связанных с коллекторами;
  - `fraud` — количество случаев телефонного мошенничества;
  - `survey` — количество звонков, определённых как опросы;
  - `financial_services` — количество звонков, связанных с финансовыми услугами;
  - `negative` — количество отрицательных оценок номера.


### 2. Item

- **Item‑классы**: `app/callfilter/items.py`
  - `CallfilterItem` — данные по нему сохраняются в файл `./data/callfilter_YYYY.MM.DD.json`.

### 3. Конвертация в Excel

Файл: `app/converter.py`:
- находит реальный путь к JSON‑файлу с данными (поддерживается формат `json`);
- читает список данных номеров;
- формирует структуру для выгрузки в Excel с колонками:
- `Телефон` (`entry["phone"]`);
- `Категория - другое` (`entry["others"]`);
- `Категория - коллекторы` (`entry["collectors"]`);
- `Категория - телефонное мошенничество` (`entry["fraud"]`);
- `Категория - опросы` (`entry["survey"]`);
- `Категория - финансовые услуги` (`entry["financial_services"]`);
- `Оценка - отрицательные` (`entry["negative"]`);

- сохраняет результат в `Callfilter YYYY.MM.DD.xlsx`.

### 4. Точка входа

Паук запускается через стандартную команду Scrapy:
- `cd app && scrapy crawl callfilter_spider`

Логика работы:
1. Инициализируется паук `callfilter_spider`.
2. Для каждого номера из файла input.txt скрапятся данные по эндпоинту https://callfilter.app/NUMBER.
3. Данные сохраняются в JSON‑файл `./data/callfilter_YYYY.MM.DD.json`.
4. При необходимости JSON конвертируется в Excel через `converter`.

## Модели / структуры данных

### Объект данных телефонного номера (JSON)

Итоговая структура элемента:

```json
{
  "phone": "79220267561",
  "fraud": 1,
  "negative": 2
}
```

Отсутствующие поля не добавляются при записи json.

## Конфиг

- **Конкурентность**
  - `CONCURRENT_REQUESTS = 8`
  - `CONCURRENT_REQUESTS_PER_DOMAIN = 4`
  - `DOWNLOAD_DELAY = 0.3`
  - `RANDOMIZE_DOWNLOAD_DELAY = True`

- **Middlewares**
  - `rotating_proxies.middlewares.RotatingProxyMiddleware`
  - `scrapy_tls_client.downloaderMiddleware.TlsClientDownloaderMiddleware`
  - `rotating_proxies.middlewares.BanDetectionMiddleware`

- **Обработка ошибок**
  - паук обрабатывает ошибки HTTP, DNS и таймауты через метод `handle_error`;
  - автоматически повторяет запросы при обнаружении капчи в URL.

## Основные зависимости

| Название                  | Описание / ссылка                                                                                 |
|---------------------------|---------------------------------------------------------------------------------------------------|
| Scrapy                    | Фреймворк для веб‑скрейпинга ([ссылка](https://scrapy.org/doc/))                                 |
| scrapy-rotating-proxies   | Ротация прокси и детекция банов ([репозиторий](https://github.com/ruvn-1fgas/scrapy-rotating-proxies/)) |
| scrapy-tls-client         | Кастомный TLS‑клиент для Scrapy                                                                   |
| python-dotenv             | Загрузка переменных окружения из `.env` ([ссылка](https://pypi.org/project/python-dotenv/))      |
| openpyxl                  | Библиотека для работы с Excel файлами                                                             |

Полный список зависимостей см. в файле `requirements.txt`.
