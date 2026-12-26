import logging
from xml.etree.ElementTree import Element

from defusedxml import ElementTree

from jobbot.config import Company
from jobbot.http import FetchError, Http
from jobbot.models import Job
from jobbot.text import html_to_text

log = logging.getLogger(__name__)


def fetch(company: Company, http: Http) -> list[Job]:
    jobs = []
    for position in _positions(company, http, "en"):
        if not _text(position, "id") or not _text(position, "name"):
            log.warning("%s: skipped a job without id or name", company.name)
            continue
        jobs.append(_to_job(company, position))

    if any(not job.description for job in jobs):
        _add_german_descriptions(company, http, jobs)
    return jobs


def _positions(company: Company, http: Http, language: str) -> list[Element]:
    root = ElementTree.fromstring(http.get(f"https://{company.host}/xml?language={language}"))
    if root.tag != "workzag-jobs":
        raise ValueError(f"unexpected XML root <{root.tag}>")
    return root.findall("position")


def _to_job(company: Company, position: Element) -> Job:
    offices = [_text(position, "office"), *((o.text or "").strip() for o in position.findall("additionalOffices/office"))]
    job_id = _text(position, "id")
    return Job(
        id=job_id,
        source=company.source,
        company=company.name,
        title=_text(position, "name"),
        location="; ".join(filter(None, offices)),
        employment_type=_text(position, "employmentType"),
        description=_description(position),
        url=_text(position, "applyUrl") or f"https://{company.host}/job/{job_id}",
        published_at=_text(position, "createdAt") or None,
    )


def _add_german_descriptions(company: Company, http: Http, jobs: list[Job]) -> None:
    try:
        german = {_text(p, "id"): _description(p) for p in _positions(company, http, "de")}
    except (FetchError, ElementTree.ParseError, ValueError) as error:
        log.warning("%s: German descriptions not available: %s", company.name, error)
        return
    for job in jobs:
        job.description = job.description or german.get(job.id, "")


def _description(position: Element) -> str:
    sections = position.findall("jobDescriptions/jobDescription")
    texts = (f"{_text(s, 'name')}\n{html_to_text(_text(s, 'value'))}".strip() for s in sections)
    return "\n\n".join(filter(None, texts))


def _text(element: Element, tag: str) -> str:
    return (element.findtext(tag) or "").strip()
