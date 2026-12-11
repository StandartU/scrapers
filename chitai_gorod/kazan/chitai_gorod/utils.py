from scrapy import Selector
import json


def process_entry(entry, data):
    if not isinstance(entry, dict):
        return entry

    new_entry = {}
    for key, value in entry.items():
        new_val = data[value]

        if isinstance(new_val, dict):
            new_val = process_entry(new_val, data)

        if isinstance(new_val, list):
            if not all(isinstance(val, int) for val in new_val):
                new_entry[key] = new_val
                continue

            new_val = [process_entry(data[val], data) for val in new_val]

        new_entry[key] = new_val
    return new_entry


def extract_access_token(selector: Selector) -> str:
    data = json.loads(selector.xpath("//script[@id='__NUXT_DATA__']/text()").get())
    structurized_data = []

    for entry in data:
        if isinstance(entry, dict):
            structurized_data.append(process_entry(entry, data))

    auth_entry = next(
        (entry.get("$sauth") for entry in structurized_data if entry.get("$sauth")),
        None,
    )
    if not auth_entry:
        raise ValueError("No authentication entry found in the data.")

    return auth_entry["accessToken"]
