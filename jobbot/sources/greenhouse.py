import html
import json
import logging

from jobbot.config import Company
from jobbot.http import Http
from jobbot.models import Job
from jobbot.text import html_to_text

log = logging.getLogger(__name__)

URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"


def fetch(company: Company, http: Http) -> list[Job]:
    jobs = []
    for item in json.loads(http.get(URL.format(token=company.token)))["jobs"]:
        if not item.get("id") or not item.get("title"):
            log.warning("%s: skipped a job without id or title", company.name)
            continue
        jobs.append(Job(
            id=str(item["id"]),
            source=company.source,
            company=company.name,
            title=item["title"].strip(),
            location=((item.get("location") or {}).get("name") or "").strip(),
            employment_type=_employment_type(item),
            # The API returns the HTML itself escaped
            description=html_to_text(html.unescape(item.get("content") or "")),
            url=item.get("absolute_url") or "",
            published_at=item.get("first_published"),
            language=item.get("language"),
        ))
    return jobs


def _employment_type(item: dict) -> str:
    values = (m.get("value") for m in item.get("metadata") or [] if m.get("name") == "Employment Type")
    return next((value for value in values if isinstance(value, str)), "")
