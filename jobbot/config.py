from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

Word = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Words = Annotated[list[Word], Field(min_length=1)]


class ConfigError(Exception):
    pass


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Company(StrictModel):
    name: Word
    source: Literal["greenhouse", "personio"]
    token: str | None = Field(None, pattern=r"^[\w-]+$")
    host: str | None = Field(None, pattern=r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$")
    favorite: bool = False

    @model_validator(mode="after")
    def check_address(self) -> "Company":
        needed = "token" if self.source == "greenhouse" else "host"
        if not getattr(self, needed):
            raise ValueError(f"{self.source} company '{self.name}' needs a {needed}")
        return self


class Locations(StrictModel):
    cities: Words
    remote_countries: list[Word] = []


class Config(StrictModel):
    companies: Annotated[list[Company], Field(min_length=1)]
    job_types: Words
    roles: Annotated[dict[str, Words], Field(min_length=1)]
    locations: Locations
    languages: Annotated[list[Literal["de", "en"]], Field(min_length=1)]
    exclude_title_words: list[Word] = []


def load_config(path: Path) -> Config:
    try:
        return Config.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except FileNotFoundError:
        raise ConfigError(f"{path} not found") from None
    except (yaml.YAMLError, UnicodeDecodeError) as error:
        raise ConfigError(f"{path} is not valid YAML: {error}") from None
    except ValidationError as error:
        lines = (f"  {'.'.join(map(str, e['loc'])) or 'config'}: {e['msg']}" for e in error.errors())
        raise ConfigError(f"{path} is invalid:\n" + "\n".join(lines)) from None
