import re


def split_text(text: str) -> tuple[int, str]:
    reds = re.compile(r"^(\d+)x\s*(.*)")

    m = reds.match(text)
    if not m:
        return 0, ""
    
    num = int(m.group(1))
    cat = m.group(2).strip()
    
    return num, cat