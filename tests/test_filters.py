import pytest

from jobbot.filters import evaluate


@pytest.mark.parametrize("fields, result, reason", [
    ({}, "match", "Data"),
    ({"title": "Data Science", "employment_type": "intern"}, "match", "intern"),
    ({"location": "Berlin; London; Munich"}, "match", "Munich"),
    ({"location": "Remote, Germany, Berlin"}, "match", "remote"),
    ({"title": "Working Student Operations", "description": "Use AI daily"}, "uncertain", "description"),
    ({"location": ""}, "uncertain", "missing"),
    ({"location": "Remote"}, "uncertain", "unclear"),
    ({"location": "Remote, Europe"}, "uncertain", "unclear"),
    ({"location": "Germany"}, "uncertain", "unclear"),
    ({"title": "Senior Working Student Data"}, "rejected", "Senior"),
    ({"title": "Data Engineer", "description": "We also offer an internship"}, "rejected", "job type"),
    ({"title": "International Data Manager"}, "rejected", "job type"),
    ({"location": "Berlin, Germany"}, "rejected", "location"),
    ({"location": "Remote, US; Berlin, Germany"}, "rejected", "location"),
    ({"language": "es"}, "rejected", "language"),
    ({"title": "Working Student Office", "description": "Maintain the kitchen"}, "rejected", "role"),
    ({"title": "Working Student Office", "description": "Maintain it", "location": ""}, "rejected", "role"),
])
def test_result_and_reason(config, make_job, fields, result, reason):
    actual, text = evaluate(make_job(**fields), config)
    assert actual == result
    assert reason in text


def test_unknown_language_is_kept_and_mentioned(config, make_job):
    result, reason = evaluate(make_job(language=None, description=""), config)
    assert result == "match"
    assert "language unknown" in reason


def test_language_is_detected_when_the_feed_has_none(config, make_job):
    german_only = config.model_copy(update={"languages": ["de"]})
    job = make_job(language=None, description="You will work with the team and our customers for a year")
    assert evaluate(job, german_only)[0] == "rejected"
