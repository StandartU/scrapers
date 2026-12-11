import datetime
from pathlib import Path
from typing import Any, AsyncIterator, Iterable

from scrapy import Spider
from scrapy.http import Request, Response
from scrapy.spidermiddlewares.httperror import HttpError
from scrapy.utils.project import get_project_settings
from twisted.internet.error import DNSLookupError, TCPTimedOutError
from twisted.python.failure import Failure

from app.callfilter.items import CallfilterItem
from app.callfilter.utils import split_text
from app.utils import read_lines


class CallfilterSpider(Spider):
    name = "calfilter_spider"

    allowed_domains = ["callfilter.app"]

    callfilter_number_url = "https://callfilter.app/{}"

    def __init__(self, name: str | None = None, input_file: Any = None, **kwargs: Any):
        super().__init__(name, **kwargs)
        self.settings = get_project_settings()
        self.input_file = input_file

        self.numbers: list[str] = []
        path = Path(self.input_file)

        if not path.exists():
            self.logger.error("Файл %s не найден", self.input_file)
            return

        for line in read_lines(self.input_file):
            num = line.strip()
            if num:
                self.numbers.append(num)

    async def start(self) -> AsyncIterator[Request]:
        self.logger.info("Parsing started: {}".format(datetime.datetime.now()))

        yield Request(
            url="https://callfilter.app/79220267561",
            method="GET",
            callback=self.process_numbers,
            errback=self.handle_error
        )

    def process_numbers(self, response: Response) -> Iterable[Request]:
        for number in self.numbers:
            url = self.callfilter_number_url.format(number)

            self.logger.info("Parsing page: {}".format(url))
            
            yield Request(
                method="GET",
                url=url,
                errback=self.errback_retry,
                callback=self.parse_number
            )
    
    def parse_number(self, response: Response) -> Iterable[CallfilterItem]:
        item = CallfilterItem()

        item["phone"] = response.url.split("/")[-1]

        self.logger.info("Parsing phone: {}".format(item["phone"]))

        item_map = {
            "другое": "others",
            "коллекторы": "collectors",
            "телефонное мошенничество": "fraud",
            "опросы": "survey",
            "финансовые услуги": "financial_services",
            "отрицательные": "negative"
        }

        for li in response.xpath("//div[contains(@class, 'categories')]//li[contains(@class, 'active')]"):
            text = li.xpath("normalize-space(text())").get() or ""
            num, cat = split_text(text)
            if cat in item_map:
                item[item_map[cat]] = num

        rating_li = response.xpath("//div[contains(@class, 'ratings')]//li[contains(@class, 'active')]")
        if rating_li:
            text = rating_li.xpath("normalize-space(text())").get()  or ""
            num, cat = split_text(text)
            if cat in item_map:
                item[item_map[cat]] = num

        yield item

    def errback_retry(self, failure: Failure) -> Iterable[Request]:
        request: Request = failure.request

        self.logger.warning(f"Retrying {request.url} due to error: {failure.value}")

        yield request.replace(dont_filter=True)

    def handle_error(self, failure: Failure) -> None:
        if failure.check(HttpError):
            self.logger.error(
                "HttpError on %s. Status code: %s",
                failure.value.response.url,
                failure.value.response.status,
            )
        elif failure.check(DNSLookupError):
            self.logger.error("DNSLookupError on %s", failure.request.url)
        elif failure.check((TimeoutError, TCPTimedOutError)):
            self.logger.error("TimeoutError on %s", failure.request.url)
