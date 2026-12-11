import json
import os
import re
from typing import Any, Dict, Generator, Iterable

from scrapy import Spider
from scrapy.http import Request, Response
from scrapy.spidermiddlewares.httperror import HttpError
from scrapy.utils.project import get_project_settings
from twisted.internet.error import DNSLookupError, TCPTimedOutError

from chitai_gorod.utils import extract_access_token


class ChitaiGorodSpider(Spider):
    name = "chitai_gorod"

    allowed_domains = ["chitai-gorod.ru"]
    start_urls = ["https://www.chitai-gorod.ru/"]

    API_URL = "https://web-gate.chitai-gorod.ru/api/v2/products?filters[categories]={}&filters[shops]={}&customerCityId={}&products[page]={}&products[per-page]={}&sortPreset=relevance&include=productTexts,publisher,publisherBrand,publisherSeries,dates,literatureWorkCycle,rating"

    # Казань
    BBOX = "[[55.67603472413467,48.954818115234374],[55.92357020072274,49.265181884765624]]"

    PICKPOINTS_API_URL = (
        "https://web-gate.chitai-gorod.ru/api/v1/pickpoints/in-area/list?"
        "page=1&perPage=200&type=own&isCheckout=false&userType=individual&"
        "bookingProductId={product_id}&bbox=" + BBOX
    )

    def __init__(self, name: str | None = None, **kwargs: Any) -> None:
        super().__init__(name, **kwargs)

        self.settings = get_project_settings()
        self.shop_ids = self.settings.get("SHOP_IDS")
        self.city_id = self.settings.get("CITY_ID")

        self.category_id = self.settings.get("CATEGORY_ID")

        self.products_per_page = self.settings.get("PRODUCTS_PER_PAGE")

        self.token = self.settings.get("TOKEN")
        self.seen_urls = set()
        if os.path.exists("seen_urls.json"):
            self.seen_urls = set(
                json.load(open("seen_urls.json", "r", encoding="utf-8"))
            )

    def start_requests(self) -> Iterable[Request]:
        yield Request(
            url="https://www.chitai-gorod.ru/product/krut-3064043",
            method="GET",
            callback=self.init_access_token,
            errback=self.handle_error,
        )

    def init_access_token(self, response: Response) -> Iterable[Request]:
        self.token = extract_access_token(response)
        for shop_id in self.shop_ids:
            yield Request(
                url=self.API_URL.format(
                    self.category_id, shop_id, self.city_id, 1, self.products_per_page
                ),
                method="GET",
                callback=self.parse,
                errback=self.handle_error,
                meta={"shop": shop_id},
                headers={"authorization": self.token},
            )

    def parse(self, response: Response, **kwargs: Any) -> Any:
        self.logger.info(
            "Received initial response from shop with ID - %d", response.meta["shop"]
        )

        data = response.json()["meta"]["pagination"]
        self.logger.info(
            "Found %d total pages with %d total products in shop with ID - %d",
            data["total_pages"],
            data["total"],
            response.meta["shop"],
        )

        for page in range(1, data["total_pages"] + 1):
            yield Request(
                url=self.API_URL.format(
                    self.category_id,
                    response.meta["shop"],
                    self.city_id,
                    page,
                    self.products_per_page,
                ),
                method="GET",
                callback=self.parse_page,
                errback=self.handle_error,
                meta={"shop": response.meta["shop"], "page": page},
                dont_filter=True,
                headers={"authorization": self.token},
            )

    def parse_page(self, response: Response) -> Iterable[Request]:
        self.logger.info(
            "Parsing page %d for shop with ID - %d",
            response.meta["page"],
            response.meta["shop"],
        )

        for entry in response.json()["data"]:
            url = f"https://www.chitai-gorod.ru/{entry['attributes']['url']}"
            if url in self.seen_urls:
                continue

            yield Request(
                url=url,
                method="GET",
                callback=self.parse_product,
                errback=self.handle_error,
                meta={"metadata": entry},
            )

    def parse_product(self, response: Response) -> Iterable[Request]:
        metadata = response.meta["metadata"]
        meta_attributes = metadata["attributes"]

        self.logger.info("Parsing product %s with url %s", metadata["id"], response.url)
        item = {}
        item["url"] = response.url
        item["metadata"] = meta_attributes
        item["pagedata"] = {}

        data = {}

        data["info_age"] = self.strip(
            response.xpath("//*[contains(@class,'product-info-age')]/text()").get()
        )

        details = {}
        for entry in response.css("ul.product-properties li"):
            key = entry.css("span.product-properties-item__title::text").get("").strip()
            value = ", ".join(
                val.strip()
                for val in entry.css(
                    "span.product-properties-item__content ::text"
                ).getall()
                if val.strip()
            )

            if key:
                details[key] = value

        data["details"] = details
        item["pagedata"] = data

        script_data = response.xpath("//script[@id='__NUXT_DATA__']/text()").get()

        if script_data:
            try:
                image_matches = re.findall(
                    r'"(pim/products/images/[^"]+?\.jpg)"', script_data
                )
                image_matches = list(dict.fromkeys(image_matches))

                base_url = "https://content.img-gorod.ru/"
                full_image_urls = [base_url + path for path in image_matches]

                item["extra_images"] = (
                    ", ".join(full_image_urls[1:]) if len(full_image_urls) > 1 else ""
                )

            except Exception as e:
                self.logger.warning(
                    f"Error when parsing images from __NUXT_DATA__: {e}"
                )
                item["extra_images"] = ""
        else:
            self.logger.warning("__NUXT_DATA__ not found")
            item["extra_images"] = ""

        yield Request(
            url=f"https://web-gate.chitai-gorod.ru/api/v1/availability/{metadata['id']}?city={self.city_id}",
            method="GET",
            callback=self.parse_availability,
            errback=self.handle_error,
            meta={"item": item},
            headers={"authorization": self.token},
        )

        yield Request(
            url=self.PICKPOINTS_API_URL.format(product_id=metadata["id"]),
            method="GET",
            callback=self.parse_price,
            errback=self.handle_error,
            meta={"item": item, "product_id": metadata["id"]},
            headers={"authorization": self.token},
        )

    def parse_availability(self, response: Response) -> Generator[Dict, None, None]:
        item = response.meta["item"]
        self.logger.info("Parsing availability for product %s", item["metadata"]["id"])

        item["availability"] = response.json()["data"]
        yield item

    def parse_price(self, response):
        item = response.meta["item"]
        self.logger.info("Parsing pickpoints for product %s", item["metadata"]["id"])
        data = json.loads(response.text)

        prices = []
        for entry in data.get("data", []):
            attrs = entry.get("attributes", {})
            stock = attrs.get("availability", {}).get("stock", 0)
            cost = attrs.get("bookingProductCost")
            if stock > 0 and cost is not None:
                prices.append(cost)

        if prices:
            item["max_price"] = max(prices)
        else:
            item["max_price"] = None

        yield item

    def strip(self, text: str | None) -> str:
        return text.strip() if isinstance(text, str) else ""

    def handle_error(self, failure) -> None:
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
