import sys

from scrapy.crawler import CrawlerProcess
from scrapy.settings import Settings

import app.callfilter.settings as s
from app.callfilter.spiders.callfilter import CallfilterSpider


def main(input_file, output_file):
    settings = Settings()

    for k in dir(s):
        if k.isupper():
            settings.set(k, getattr(s, k))

    settings.set("FEEDS", {
            output_file: {
            "format": "json",
            "encoding": "utf-8",
            "store_empty": False,
            "fields": None,
            "overwrite": True,
        }
    })

    process = CrawlerProcess(settings)
    process.crawl(CallfilterSpider, input_file=input_file)
    process.start()

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])