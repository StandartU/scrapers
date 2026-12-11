# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy


class CallfilterItem(scrapy.Item):
    phone = scrapy.Field()
    others = scrapy.Field()
    collectors = scrapy.Field()
    fraud = scrapy.Field()
    survey = scrapy.Field()
    financial_services = scrapy.Field()
    negative = scrapy.Field()
