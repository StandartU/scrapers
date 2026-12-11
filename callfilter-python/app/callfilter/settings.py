# Scrapy settings for gosuslugi_accredited project
#
# For simplicity, this file contains only settings considered important or
# commonly used. You can find more settings consulting the documentation:
#
#     https://docs.scrapy.org/en/latest/topics/settings.html
#     https://docs.scrapy.org/en/latest/topics/downloader-middleware.html
#     https://docs.scrapy.org/en/latest/topics/spider-middleware.html
import os
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()

BOT_NAME = "callfilter"

# Logging Configuration
if not os.path.exists("./logs"):
    os.makedirs("./logs")

LOG_LEVEL = "INFO"
LOG_FILE = f"./logs/callfilter_{datetime.now().strftime('%Y.%m.%d')}.log"


INPUT_FILE = "input.txt"

SPIDER_MODULES = ["app.callfilter.spiders"]
NEWSPIDER_MODULE = "app.callfilter.spiders"

# User Agent
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 YaBrowser/24.10.0.0 Safari/537.36"

# Robots.txt
ROBOTSTXT_OBEY = False

# Concurrency Settings
CONCURRENT_REQUESTS = 16
CONCURRENT_REQUESTS_PER_DOMAIN = 8

DOWNLOAD_DELAY = 0.25 / 64

RETRY_ENABLED = True
RETRY_TIMES = 10

# Cookies
COOKIES_ENABLED = True
COOKIES_DEBUG = False

# Reactor and Encoding
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"

# Feed Export Configuration
FEEDS = {
    f"./data/callfilter_{datetime.now().strftime('%Y.%m.%d')}.json": {
        "format": "json",
        "encoding": "utf-8",
        "store_empty": False,
        "fields": None,
        "overwrite": True,
    }
}
