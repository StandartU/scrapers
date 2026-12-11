from collections.abc import Iterable
from math import ceil
from typing import Any

from scrapy import Spider
from scrapy.http import Request, Response
from scrapy.spidermiddlewares.httperror import HttpError
from scrapy.utils.project import get_project_settings
from twisted.internet.error import DNSLookupError, TCPTimedOutError

from hh import utils
from hh.items import VacancyItem


class HhVacanciesSpider(Spider):
    name = "vacancies"
    allowed_domains = ["hh.ru"]

    # API_URL = "https://spb.hh.ru/search/vacancy?text=%28Middle+OR+senior%29+AND+%28java+OR+React%29&salary=200000&area=113&professional_role=96&professional_role=124&professional_role=10&ored_clusters=true&search_field=name&search_field=description&excluded_text=&employment_form=FULL&work_format=REMOTE&hhtmFrom=vacancy_search_list&hhtmFromLabel=vacancy_search_line&page={page}"
    API_URLS = [
        "https://kirov.hh.ru/search/vacancy?ored_clusters=true&text=python+and+software&search_field=name&search_field=company_name&search_field=description&enable_snippets=false&hhtmSource=vacancy_search_list&hhtmSourceLabel=vacancy_search_list&hhtmFrom=vacancy_search_list&hhtmFromLabel=chip_filter&L_save_area=true"
    ]

    def __init__(
        self,
        **kwargs: Any,
    ) -> None:
        self.logger.info("Starting HHVacancies spider")

        super().__init__(**kwargs)

        self.settings = get_project_settings()
        self.items_per_page = self.settings.get("ITEMS_PER_PAGE")
        self.max_items = self.settings.get("MAX_ITEMS")
        self.max_pages = self.settings.get("MAX_PAGES")
        self.hh_token = self.settings.get("HH_TOKEN")

        self.seen_vacancies = set()

    def start_requests(self) -> Iterable[Request]:
        for url in self.API_URLS:
            yield Request(url=url, callback=self.create_areas_urls, meta={"url": url})

    def create_areas_urls(self, response: Response) -> Iterable[Request]:
        areas: list[str] = utils.extract_script(response)["searchClustersOrder"]["area"]
        from_url = response.meta.get("url", "")

        for area in areas:
            area_url = utils.add_url_param(from_url, "area", area)

            yield Request(
                url=area_url,
                callback=self.create_subarea_urls,
                meta={"url": area_url},
                dont_filter=True,
            )

    def create_subarea_urls(self, response: Response) -> Iterable[Request]:
        search_cluster: dict[str, Any] = utils.extract_script(response)[
            "searchClustersOrder"
        ]
        districts = search_cluster.get("district", None)
        from_url = response.meta.get("url", "")
        if districts is not None:
            for district in districts:
                subarea_url = utils.add_url_param(from_url, "district", district)

                yield self.create_pagination_request(
                    page=0,
                    callback=self.parse,
                    url=subarea_url,
                )
        else:
            yield self.create_pagination_request(
                page=0,
                callback=self.parse,
                url=from_url,
            )

    def parse(self, response: Response) -> Iterable[Request]:
        total_vacancies = utils.extract_script(response)["searchCounts"]
        if total_vacancies > self.max_items:
            self.logger.warning(f"Over {self.max_items} vacancies")

        total_pages = ceil(total_vacancies / self.items_per_page)
        total_pages = min(total_pages, self.max_pages)

        yield from self.parse_page(response)

        url = response.meta.get("url", None)

        if url is None:
            return

        for page in range(1, total_pages + 1):
            yield self.create_pagination_request(page, self.parse_page, url)

    def parse_page(self, response: Response) -> Iterable[Request]:
        self.logger.info(
            "Parsing page %s %s",
            response.meta["page"],
            response.url,
        )

        for vacancy in utils.extract_script(response)["vacancySearchResult"][
            "vacancies"
        ]:
            if vacancy["vacancyId"] in self.seen_vacancies:
                self.logger.info(
                    "Vacancy %s already processed in this run. Skipping.",
                    vacancy["vacancyId"],
                )
                continue

            self.seen_vacancies.add(vacancy["vacancyId"])

            if not vacancy["company"].get("id"):
                self.logger.info(
                    "Vacancy %s has no company ID. Skipping.",
                    vacancy["vacancyId"],
                )
                continue
            self.logger.info(
                "Write to data: %s",
                vacancy["vacancyId"],
            )

            yield Request(
                url=f"https://hh.ru/vacancy/{vacancy['vacancyId']}",
                callback=self.parse_vacancy,
                cb_kwargs={"vacancy": vacancy},
            )

    def parse_vacancy(self, response, vacancy):
        description = response.xpath(
            "normalize-space(string(//div[@data-qa='vacancy-description']))"
        ).get()

        vacancy["description"] = description

        yield VacancyItem(**vacancy)

    def create_pagination_request(
        self, page: int, callback: classmethod, url: str
    ) -> Request:

        _url = utils.get_validated_page(url, self.items_per_page)

        return Request(
            url=url.format(page=page),
            method="GET",
            callback=callback,
            errback=self.handle_error,
            meta={"page": page, "url": _url},
            dont_filter=True,
        )

    def handle_error(self, failure) -> None:
        if failure.check(HttpError):
            response = failure.value.response
            status_code = response.status

            self.logger.error(
                "HttpError on %s. Status code: %s",
                response.url,
                status_code,
            )
        elif failure.check(DNSLookupError):
            self.logger.error("DNSLookupError on %s", failure.request.url)
        elif failure.check((TimeoutError, TCPTimedOutError)):
            self.logger.error("TimeoutError on %s", failure.request.url)
