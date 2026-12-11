import json
import re
from urllib.parse import parse_qs, unquote, urlparse

from requests.compat import urlencode, urlunparse
from scrapy import Selector


def extract_script(selector: Selector) -> dict | list:
    return json.loads(
        selector.xpath("//template[@id='HH-Lux-InitialState']/text()").get()
    )


def add_url_param(url: str, name: str, value: str | int | float) -> str:
    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    params[name] = [str(value)]

    new_query = urlencode(params, doseq=True)
    return urlunparse(parsed._replace(query=new_query))

def get_validated_page(url: str, items_per_page: int) -> str:
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    params.pop("page", None)
    params["page"] = "{page}"
    params.pop("items_on_page", None)
    params["items_on_page"] = items_per_page

    new_query = urlencode(params, doseq=True, safe="{page}")
    new_url = urlunparse(parsed._replace(query=new_query))
    return new_url


def build_pdf_url(
        domain: str,
        hash_value: str,
        salary: int | None,
        currency: str | None,
        id: int,
        pos_name: str
        ) -> str:
    if salary is not None and currency is not None:
        return (
            f"https://{domain}/resume_converter/{pos_name}_{salary}_{currency}_id{id}.pdf"
            f"?hash={hash_value}&type=pdf&hhtmFrom=resume_list&hhtmSource=resume"
        )
    else:
        return (
            f"https://{domain}/resume_converter/{pos_name}_nosalary_id{id}.pdf"
            f"?hash={hash_value}&type=pdf&hhtmFrom=resume_list&hhtmSource=resume"
        )


def extract_pdf_filename(pdf_url: str) -> str:
    parsed = urlparse(pdf_url)
    path = parsed.path

    filename = path.split("/")[-1]
    filename = unquote(filename)
    filename = re.sub(r"[^A-Za-zА-Яа-я0-9 _\-.]", "", filename)

    return filename


def is_hh_resume_url(url: str) -> bool:
    pattern = r"^https://[a-zA-Z0-9\-]+\.hh\.ru/search/resume"
    return bool(re.match(pattern, url))
