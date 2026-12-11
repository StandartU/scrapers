# Scrapy settings for gosuslugi_accredited project
#
# For simplicity, this file contains only settings considered important or
# commonly used. You can find more settings consulting the documentation:
#
#     https://docs.scrapy.org/en/latest/topics/settings.html
#     https://docs.scrapy.org/en/latest/topics/downloader-middleware.html
#     https://docs.scrapy.org/en/latest/topics/spider-middleware.html
import os
from dotenv import load_dotenv

from datetime import datetime

load_dotenv()

BOT_NAME = "chitai_gorod"

# Logging Configuration
LOG_LEVEL = "INFO"
os.makedirs("logs", exist_ok=True)
LOG_FILE = f"./logs/books_{datetime.now().strftime('%Y.%m.%d')}.log"

SPIDER_MODULES = ["chitai_gorod.spiders"]
NEWSPIDER_MODULE = "chitai_gorod.spiders"

# User Agent
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 YaBrowser/24.10.0.0 Safari/537.36"

# Robots.txt
ROBOTSTXT_OBEY = False

# Concurrency Settings
# CONCURRENT_REQUESTS = 128 / 8
# CONCURRENT_REQUESTS_PER_DOMAIN = 128 / 8

# DOWNLOAD_DELAY = 0.25 / 64
CONCURRENT_REQUESTS = 128 / 2
CONCURRENT_REQUESTS_PER_DOMAIN = 128 / 2

DOWNLOAD_DELAY = 0.25 / 128

# Cookies
COOKIES_ENABLED = True
COOKIES_DEBUG = False

# Reactor and Encoding
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"

# Feed Export Configuration
FEEDS = {
    f"./data/books_{datetime.now().strftime('%Y.%m.%d')}.json": {
        "format": "json",
        "encoding": "utf-8",
        "store_empty": False,
        "fields": None,
        "overwrite": True,
    }
}

SHOP_IDS = [346, 667, 938]
CITY_ID = 43
CATEGORY_ID = 18030
PRODUCTS_PER_PAGE = 48

TOKEN = "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3MzQwNjg0ODQsImlhdCI6MTczMzkwMDQ4NCwiaXNzIjoiL2FwaS92MS9hdXRoL2Fub255bW91cyIsInN1YiI6IjgyYWQ5YTIwODRkYzU1YTRiOGQxOGJkMzdhOTNlNzRkN2I1NTkzMGFjMTQ5MzRjNDQ3ZDU4MWZjYzVhOTZkYmEiLCJ0eXBlIjoxMH0.X8DKxYG9kd2ECTPVBJDzq-B8myp0q9M-20im5YJ8m5o"


PROXY_ENABLED = False

if PROXY_ENABLED:
    DOWNLOADER_MIDDLEWARES = {
        "scrapy_tls_client.downloaderMiddleware.TlsClientDownloaderMiddleware": 615,
        "scrapy.downloadermiddlewares.httpcompression.HttpCompressionMiddleware": None,
        "rotating_proxies.middlewares.RotatingProxyMiddleware": 610,
        "rotating_proxies.middlewares.BanDetectionMiddleware": 620,
    }

    ROTATING_PROXY_LIST_PATH = os.getenv("ROTATING_PROXY_LIST_PATH")
    ROTATING_PROXY_LIST_X_KEY = os.getenv("ROTATING_PROXY_LIST_X_KEY")


ROTATING_PROXY_LIST_PATH = ".proxies"
