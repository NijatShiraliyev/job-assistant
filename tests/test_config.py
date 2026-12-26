import pytest

from conftest import FIXTURES
from jobbot.config import ConfigError, load_config

VALID = (FIXTURES / "config.yaml").read_text(encoding="utf-8")


def test_loads_valid_config(config):
    assert [(c.name, c.source, c.favorite) for c in config.companies] == [
        ("Acme", "greenhouse", True), ("Beispiel", "personio", False)]


@pytest.mark.parametrize("old, new, message", [
    ("token: acme, ", "", "needs a token"),
    ("host: beispiel.jobs.personio.de", "token: x", "needs a host"),
    ("host: beispiel.jobs.personio.de", "host: https://beispiel.jobs.personio.de/xml", "host"),
    ("source: greenhouse", "source: linkedin", "source"),
    ("job_types:", "job_typos:", "job_types"),
    ("[Munich, München]", "[]", "locations.cities"),
    ("languages: [de, en]", "languages: [fr]", "languages"),
    ("roles:", "roles: [", "not valid YAML"),
])
def test_reports_invalid_config_clearly(tmp_path, old, new, message):
    path = tmp_path / "config.yaml"
    path.write_text(VALID.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load_config(path)


def test_reports_missing_config(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "config.yaml")
