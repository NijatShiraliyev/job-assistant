from datetime import UTC, datetime, timedelta

import pytest

from jobbot.storage import Store, StoreError

NOW = datetime(2026, 1, 1, 10, tzinfo=UTC)


def match(job):
    return "match", "ok"


def reject(job):
    return "rejected", "no"


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "jobs.json")


def test_round_trip(store, make_job):
    store.merge([make_job()], match, NOW)
    assert store.save()
    assert Store(store.path).jobs == store.jobs


def test_same_id_is_stored_once_and_keeps_history(store, make_job):
    store.merge([make_job()], match, NOW)
    store.jobs[0].notified = True
    store.merge([make_job(title="Working Student Data II")], match, NOW + timedelta(days=90))
    [job] = store.jobs
    assert (job.title, job.notified, job.first_seen) == ("Working Student Data II", True, NOW)


def test_same_title_and_location_in_one_feed_is_stored_once(store, make_job):
    jobs = [make_job(title="Data Intern (m/w/d)"), make_job(id="2", title="data  intern (f/m/x)")]
    store.merge(jobs, match, NOW)
    store.merge(jobs, match, NOW)
    assert [j.id for j in store.jobs] == ["1"]


def test_different_location_is_a_different_job(store, make_job):
    store.merge([make_job(), make_job(id="2", location="Berlin")], match, NOW)
    assert len(store.jobs) == 2


@pytest.mark.parametrize("days, ids", [(59, ["2"]), (60, ["1", "2"])])
def test_repost_is_a_duplicate_only_within_60_days(store, make_job, days, ids):
    store.merge([make_job()], match, NOW)
    store.jobs[0].notified = True
    store.merge([make_job(id="2", url="https://example.com/2")], match, NOW + timedelta(days=days))
    assert [j.id for j in store.jobs] == ids
    assert store.jobs[-1].url == "https://example.com/2"
    assert store.jobs[-1].notified is (days < 60)


def test_repost_that_stays_online_is_never_reported_as_new(store, make_job):
    store.merge([make_job()], match, NOW)
    for day in range(1, 100):
        store.merge([make_job(id="2")], match, NOW + timedelta(days=day))
    assert len(store.jobs) == 1


def test_description_is_saved_only_for_relevant_jobs(store, make_job):
    store.merge([make_job()], match, NOW)
    assert store.jobs[0].description == "Some text"
    store.merge([make_job()], reject, NOW)
    assert store.jobs[0].description == ""


def test_job_that_left_the_feed_keeps_its_description(store, make_job):
    store.merge([make_job()], match, NOW)
    store.merge([], match, NOW + timedelta(days=1))
    assert store.jobs[0].description == "Some text"


def test_file_is_written_only_if_something_changed(store, make_job):
    store.merge([make_job()], match, NOW)
    assert store.save()
    store.merge([make_job()], match, NOW + timedelta(hours=5))
    assert not store.save()
    store.merge([make_job()], match, NOW + timedelta(days=1))
    assert store.save()


def test_broken_file_is_reported_and_kept(tmp_path):
    path = tmp_path / "jobs.json"
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(StoreError, match="jobs.json"):
        Store(path)
    assert path.read_text(encoding="utf-8") == "{broken"
