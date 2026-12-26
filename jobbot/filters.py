from typing import Literal

from jobbot.config import Config, Locations
from jobbot.models import Job, Result
from jobbot.text import contains_word, detect_language, find_word

REMOTE_WORDS = ("remote", "home office", "homeoffice")
WIDE_REGIONS = ("Europe", "Europa", "EU", "EMEA", "DACH", "worldwide", "weltweit", "anywhere")

LocationFit = Literal["yes", "no", "unclear"]


def evaluate(job: Job, config: Config) -> tuple[Result, str]:
    if word := find_word(job.title, config.exclude_title_words):
        return "rejected", f"excluded word in title: {word}"

    job_type = find_word(job.title, config.job_types) or find_word(job.employment_type, config.job_types)
    if not job_type:
        return "rejected", "job type does not fit"

    location_fit, location = _check_location(job.location, config.locations)
    if location_fit == "no":
        return "rejected", f"location does not fit: {job.location}"

    language = job.language or detect_language(f"{job.title}\n{job.description}")
    if language and language not in config.languages:
        return "rejected", f"language does not fit: {language}"

    keywords = [word for words in config.roles.values() for word in words]
    title_role = find_word(job.title, keywords)
    role = title_role or find_word(job.description, keywords)
    if not role:
        return "rejected", "no role keyword found"

    facts = [f"job type: {job_type}", location, f"role in {'title' if title_role else 'description only'}: {role}"]
    if not language:
        facts.append("language unknown")
    return "match" if title_role and location_fit == "yes" else "uncertain", ", ".join(facts)


def _check_location(location: str, wanted: Locations) -> tuple[LocationFit, str]:
    if not location:
        return "unclear", "location missing"
    if city := find_word(location, wanted.cities):
        return "yes", f"location: {city}"

    unclear = False
    for part in location.split(";"):
        remote = find_word(part, REMOTE_WORDS)
        country = find_word(part, wanted.remote_countries)
        if remote and country:
            return "yes", f"location: remote in {country}"
        only_remote = remote and contains_word(remote, part)
        only_country = country and contains_word(country, part)
        unclear |= bool(only_remote or only_country or find_word(part, WIDE_REGIONS))
    return ("unclear", f"location unclear: {location}") if unclear else ("no", "")
