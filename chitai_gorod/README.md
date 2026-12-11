# Читай город

Сбор книг с Казани/Мск по выбранным городам

## Запуск

- Локально
    1. Клонировать репозиторий `git clone https://git.verba-group.ru/backend/parser-services/parsers/chitai_gorod.git`
    2. Установить зависимости `pip install -r requirements.txt`
    3. Переходим в необходимую сабдиректорию - `msk`/`kazan`, запускаем паука
    4. `scrapy crawl chitai_gorod`

## Конфигурация

Конфиг указывается в файле `.env` рядом с каждым проектом

```env
ROTATING_PROXY_LIST_PATH=""
ROTATING_PROXY_LIST_X_KEY=""
LOKILOG_URL=""
```

Также, если по какой-то причине сбор был прерван, то можно создать файл `seen_urls.json`, в котором будет лежать **список ссылок** на уже собранные товары

### Магазины

Чаще всего приходится менять магазины в МСК\
Для этого:

1. Переходим на <https://www.chitai-gorod.ru/shops>
2. Открываем консоль, перехватываем ответ вида `https://web-gate.chitai-gorod.ru/api/v1/order-info/shop`
3. Меняем магазины в `settings.py`. Меньшее число - значение ключа providerPickpointId
4. В идеале себе же оставлять комментарии в каком виде адрес магазина передал заказчик и в каком виде адрес записан в данных с API

## Конвертация

После сбора открываем `converter.py`, меняем дату при необходимости (файл может быть собран вчера, конвертер запускается сегодня и т.д.)\
Запускаем конвертер

`converter_category.py` нужен только после сбора с онлайн магазина (или одной конкретной категории)\
Не разбивает файл на листы с разными категориями

## Основные зависимости

| Название                | Ссылка                                                          |
|-------------------------|-----------------------------------------------------------------|
| Scrapy                  | [Ссылка](https://scrapy.org/doc/)                               |
| python-dotenv           | [Ссылка](https://pypi.org/project/python-dotenv/)               |
| scrapy-rotating-proxies | [Ссылка](https://github.com/ruvn-1fgas/scrapy-rotating-proxies) |
| openpyxl                | [Ссылка](https://pypi.org/project/openpyxl/)                    |
| tqdm                    | [Ссылка](https://pypi.org/project/tqdm/)                        |
