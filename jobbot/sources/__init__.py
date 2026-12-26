from jobbot.config import Company
from jobbot.http import Http
from jobbot.models import Job
from jobbot.sources import greenhouse, personio

ADAPTERS = {"greenhouse": greenhouse.fetch, "personio": personio.fetch}


def fetch_jobs(company: Company, http: Http) -> list[Job]:
    return ADAPTERS[company.source](company, http)
