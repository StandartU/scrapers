import os
import shutil
from math import ceil
from typing import Any, Dict, Iterable, Optional, Union
from urllib.parse import urlparse

from scrapy import Spider
from scrapy.http import Request, Response
from scrapy.spidermiddlewares.httperror import HttpError
from scrapy.utils.project import get_project_settings
from twisted.internet.error import DNSLookupError, TCPTimedOutError

import hh.utils as utils
from hh.items import ResumeItem


class HhResumesSpider(Spider):
    name = "resumes"
    allowed_domains = ["hh.ru"]

    # API_URL = "https://spb.hh.ru/search/resume?from=suggest_post&isDefaultArea=true&ored_clusters=true&order_by=relevance&search_period=0&logic=normal&pos=full_text&exp_period=all_time&gender=unknown&filter_exp_period=all_time&relocation=living_or_relocation&L_save_area=true&text=%D0%9F%D0%BE%D0%B2%D0%B0%D1%80-%D1%83%D0%BD%D0%B8%D0%B2%D0%B5%D1%80%D1%81%D0%B0%D0%BB&area=1438&area=53&search_session_id=90894111-b2a2-4a74-ae5d-1c60be43afc1"

    def __init__(
            self,
            search_url: Optional[str] = None,
            output_zip: Optional[str] = None,
            **kwargs: Dict[Any, Any]):
        
        self.logger.info("Starting HH Resumes spider")
        super().__init__(**kwargs)

        if search_url is None:
            raise ValueError("Use -a search_url=URL")
        if output_zip is None:
            raise ValueError("Use -a output_zip=ZIP_FILE_NAME. "
                             "ZIP_FILE_NAME should be unique")
        
        self.settings = get_project_settings()
        self.output_zip = output_zip
        self.items_per_page = self.settings.get("ITEMS_PER_PAGE")
        self.max_items = self.settings.get("MAX_ITEMS")
        self.max_pages = self.settings.get("MAX_PAGES")
        self.hh_token = self.settings.get("HH_TOKEN")
        self.pdf_dir = self.settings.get("PDF_DIR")
        self.zip_dir = self.settings.get("ZIP_DIR")

        if os.path.exists(self.pdf_dir):
            shutil.rmtree(self.pdf_dir)

        os.makedirs(self.pdf_dir, exist_ok=True)
        os.makedirs(self.zip_dir, exist_ok=True)

        self.logger.info(
            "PDF directory cleaned and recreated: %s",
            self.pdf_dir
        )

        self.API_URL = utils.get_validated_page(search_url, self.items_per_page)

        parsed = urlparse(search_url)
        self.domain = parsed.netloc

        # self.API_URL = "https://spb.hh.ru/search/resume?area=1438&area=53&exp_period=all_time&logic=normal&no_magic=true&order_by=relevance&ored_clusters=true&pos=full_text&search_period=0&text=%D0%9F%D0%BE%D0%B2%D0%B0%D1%80-%D1%83%D0%BD%D0%B8%D0%B2%D0%B5%D1%80%D1%81%D0%B0%D0%BB&items_on_page=20&page={}&search_session_id=90894111-b2a2-4a74-ae5d-1c60be43afc1"

        self.seen_vacancies = set()

    def start_requests(self) -> Iterable[Request]:
        yield self.create_pagination_request(
            page=0,
            callback=self.parse,
        )

    def parse(self, response: Response) -> Iterable[Request]:
        total_resumes = utils.extract_script(response)["searchCounts"]["value"]

        self.logger.info(total_resumes)

        if total_resumes > self.max_items:
            self.logger.warning(f"Over {self.max_items} resumes")

        total_pages = ceil(total_resumes / self.items_per_page)
        if total_pages > self.max_pages:
            total_pages = self.max_pages

        yield from self.parse_page(response)
        for page in range(1, total_pages+1):
            yield self.create_pagination_request(
                page,
                self.parse_page,
            )

    def parse_page(self, response: Response) -> Iterable[Union[Request, ResumeItem]]:
        self.logger.info(
            "Parsing page %s",
            response.meta["page"],
        )

        for resume in utils.extract_script(response)["resumeSearchResult"]["resumes"]:
            resume_id = resume["_attributes"]["id"]
            resume_hash = resume["_attributes"]["hash"]
            if resume_id in self.seen_vacancies:
                self.logger.info(
                    "Resume %s already processed in this run. Skipping.",
                    resume_id,
                )
                continue

            self.seen_vacancies.add(resume_id)

            pos_name_list = resume.get("title", [])
            if pos_name_list:
                pos_name = pos_name_list[0].get("string")
                pos_name = pos_name.replace("/", " ").replace(".", " ").replace(";", " ")
            else:
                pos_name = "unnamed"
            
            salary_list = resume.get("salary", [])
            if salary_list != []:
                salary = salary_list[0]["amount"]
                currency = salary_list[0]["currency"]
            else:
                salary, currency = None, None

            url = utils.build_pdf_url(
                self.domain,
                resume_hash,
                salary,
                currency,
                resume_id,
                pos_name
            )
                
            yield Request(
                url=url,
                method="GET",
                callback=self.get_resume_pdf,
                headers={"Cookie": f"hhtoken={self.hh_token};"},
                meta={"hash": resume_hash, "id": resume_id},
                dont_filter=True,
            )

            yield ResumeItem(**resume)
    
    def get_resume_pdf(self, response: Response) -> None:
        resume_id = response.meta["id"]
        resume_hash = response.meta["hash"]

        self.logger.info(
            "Parsing PDF with Id:{} and hash:{}".format(resume_id, resume_hash)
        )
        pdf_file_name = utils.extract_pdf_filename(response.request.url)

        os.makedirs(self.pdf_dir, exist_ok=True)

        file_path = os.path.join(self.pdf_dir, pdf_file_name)

        with open(file_path, "wb") as f:
            f.write(response.body)

        self.logger.info(f"Saved PDF: {file_path}")

    def create_pagination_request(
        self, page: int, callback: classmethod
    ) -> Request:
        return Request(
            url=self.API_URL.format(page=page),
            method="GET",
            callback=callback,
            errback=self.handle_error,
            headers={"Cookie": f"hhtoken={self.hh_token};"},
            meta={"page": page},
            dont_filter=True,
        )

    def closed(self, reason):
        zip_path = os.path.join(self.zip_dir, self.output_zip)
        shutil.make_archive(zip_path, "zip", self.pdf_dir)

        self.logger.info(f"PDF archive created: {zip_path}.zip")

    def handle_error(self, failure) -> None:
        if failure.check(HttpError):
            response = failure.value.response
            status_code = response.status

            self.logger.error(
                "HttpError on %s. Status code: %s",
                response.url,
                status_code
            )
        elif failure.check(DNSLookupError):
            self.logger.error("DNSLookupError on %s", failure.request.url)
        elif failure.check((TimeoutError, TCPTimedOutError)):
            self.logger.error("TimeoutError on %s", failure.request.url)
