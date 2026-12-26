from conftest import PERSONIO_URL, FakeHttp
from jobbot.sources import fetch_jobs


def test_greenhouse_maps_all_fields(config, pages):
    job = fetch_jobs(config.companies[0], FakeHttp(pages))[0]
    assert job.model_dump() == {
        "id": "101", "source": "greenhouse", "company": "Acme", "title": "Working Student - Machine Learning",
        "location": "Munich, Germany", "employment_type": "Fixed term",
        "description": "Build models & tools.\n- Python", "url": "https://example.com/jobs/101",
        "published_at": "2026-10-01T09:00:00-04:00", "language": "en",
    }


def test_greenhouse_tolerates_missing_fields(config, pages):
    jobs = fetch_jobs(config.companies[0], FakeHttp(pages))
    assert [j.id for j in jobs] == ["101", "102", "103"]
    assert (jobs[2].location, jobs[2].description, jobs[2].employment_type) == ("", "", "")


def test_personio_maps_all_fields_with_german_fallback(config, pages):
    job = fetch_jobs(config.companies[1], FakeHttp(pages))[0]
    assert job.model_dump() == {
        "id": "201", "source": "personio", "company": "Beispiel", "title": "Data Analytics (m/w/d)",
        "location": "München; Berlin", "employment_type": "intern",
        "description": "Aufgaben\n- Du arbeitest mit Daten.", "url": "https://beispiel.jobs.personio.de/job/201",
        "published_at": "2026-06-19T11:29:29+00:00", "language": None,
    }


def test_personio_tolerates_missing_tags(config, pages):
    jobs = fetch_jobs(config.companies[1], FakeHttp(pages))
    assert [j.id for j in jobs] == ["201", "202"]
    assert (jobs[1].location, jobs[1].employment_type, jobs[1].published_at) == ("", "", None)
    assert jobs[1].url == "https://beispiel.jobs.personio.de/job/202"


def test_personio_keeps_jobs_if_german_fallback_fails(config, pages):
    del pages[PERSONIO_URL + "de"]
    assert len(fetch_jobs(config.companies[1], FakeHttp(pages))) == 2
