# Scrapy settings for gosuslugi_accredited project
#
# For simplicity, this file contains only settings considered important or
# commonly used. You can find more settings consulting the documentation:
#
#     https://docs.scrapy.org/en/latest/topics/settings.html
#     https://docs.scrapy.org/en/latest/topics/downloader-middleware.html
#     https://docs.scrapy.org/en/latest/topics/spider-middleware.html

import inspect
import os
import sys
from datetime import datetime

from dotenv import load_dotenv

from hh.items import *

load_dotenv()

BOT_NAME = "hh"

# Proxy Configuration
PROXY_ENABLED = False

# Logging Configuration
LOG_LEVEL = "INFO"
LOGSTATS_INTERVAL = 60
os.makedirs("logs", exist_ok=True)
LOG_FILE = f"./logs/{datetime.now().strftime('%Y.%m.%d')}.log"

# EXTENSIONS = {
# "scrapy.extensions.logstats.LogStats": None,
# "hh.extensions.LogStats": 500,
# }

SPIDER_MODULES = ["hh.spiders"]
NEWSPIDER_MODULE = "hh.spiders"


# User Agent
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 YaBrowser/24.10.0.0 Safari/537.36"

# Robots.txt
ROBOTSTXT_OBEY = False

# Concurrency Settings
CONCURRENT_REQUESTS = 4
CONCURRENT_REQUESTS_PER_DOMAIN = 4

DOWNLOAD_DELAY = 0.25 / 32

# Cookies
COOKIES_ENABLED = False
COOKIES_DEBUG = False

# Pipelines
ITEM_PIPELINES = {}

# Reactor and Encoding
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"


# Feed Export Configuration
FEED_TEMPLATE = {
    "format": "json",
    "encoding": "utf-8",
    "store_empty": False,
    "fields": None,
    "overwrite": True,
}

PDF_DIR = "./data/pdf/"
ZIP_DIR = "./data/zip/"

ITEM_CLASSES = [
    cls
    for name, cls in inspect.getmembers(
        sys.modules[f"{BOT_NAME}.items"], inspect.isclass
    )
    if hasattr(cls, "feed_name") and cls != DynamicItem
]

FEEDS = {
    f"./data/{item_class.feed_name}_{datetime.now().strftime('%Y.%m.%d')}.json": {
        **FEED_TEMPLATE,
        "item_classes": [item_class],
    }
    for item_class in ITEM_CLASSES
}

# Proxy Configuration
if PROXY_ENABLED:
    DOWNLOADER_MIDDLEWARES = {
        "rotating_proxies.middlewares.RotatingProxyMiddleware": 610,
        "rotating_proxies.middlewares.BanDetectionMiddleware": 620,
    }

    ROTATING_PROXY_LIST_PATH = os.getenv("ROTATING_PROXY_LIST_PATH")
    ROTATING_PROXY_LIST_X_KEY = os.getenv("ROTATING_PROXY_LIST_X_KEY")


# Variables
BOT_TOKEN = os.getenv("BOT_TOKEN")
USER_CHAT_IDS = os.getenv("USER_IDS", "").split(",")
HH_TOKEN = os.getenv("HH_TOKEN")

ITEMS_PER_PAGE = 50
MAX_ITEMS = 2000
MAX_PAGES = MAX_ITEMS // ITEMS_PER_PAGE
