import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import urlopen


class Projects(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            url = urlsplit(dict(attrs).get("href", ""))
            if url.hostname == "mikeroute66.github.io" and url.path != "/":
                self.paths.append(url.path)


def visit_count(path):
    url = "https://mikeroute66.goatcounter.com/counter/" + quote(path, safe="") + ".json"
    try:
        response = urlopen(url, timeout=15)
    except HTTPError as error:
        if error.code != 404:
            raise
        response = error
    with response:
        digits = re.sub(r"[,\.\s']", "", json.load(response)["count"])
    if not re.fullmatch(r"[0-9]+", digits):
        raise ValueError(f"Invalid visit count for {path}")
    return int(digits)


def build(output):
    projects = Projects()
    projects.feed(Path("index.html").read_text(encoding="utf-8"))
    paths = list(dict.fromkeys(projects.paths))
    if not paths:
        raise ValueError("No MiNDweb projects found")
    with ThreadPoolExecutor(max_workers=4) as pool:
        counts = dict(zip(paths, pool.map(visit_count, paths), strict=True))
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile("index.html", output / "index.html")
    (output / "visit-counts.json").write_text(json.dumps(counts) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
