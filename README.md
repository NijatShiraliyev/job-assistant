# jobbot

A small Python bot that reads job postings from Greenhouse and Personio career feeds, filters them by keywords and
sends new matches to Telegram. It runs every hour with GitHub Actions.

## Installation

Requires Python 3.12 or newer.

```
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

```
python -m jobbot run <data-folder> --dry-run   # print results, send and save nothing
python -m jobbot run <data-folder>             # save jobs and send matches
python -m jobbot chat-id <data-folder>         # show your Telegram chat ID
pytest                                         # run the tests
```

## Data folder

Config and results are kept in a separate private folder:

| File | Content |
|---|---|
| `config.yaml` | companies and filter keywords |
| `.env` | `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` for local runs |
| `jobs.json` | all jobs, created by the bot |
| `.github/workflows/run.yml` | hourly run |

See [tests/fixtures/config.yaml](tests/fixtures/config.yaml) for an example config. Greenhouse companies need a
`token`, Personio companies need a `host`.

## Filter results

| Result | Meaning |
|---|---|
| `match` | job type, location and language fit, and a role keyword is in the title |
| `uncertain` | role keyword only in the description, or location missing or unclear |
| `rejected` | everything else |

Only `match` jobs are sent to Telegram. The result and its reason are saved in `jobs.json`.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and add its token to `.env`.
2. Send your bot a message, run the `chat-id` command and add the ID to `.env`.
3. Push the data folder to its own private GitHub repository. If your code repository is not called `job-assistant`,
   change the name in `run.yml`.
4. In the data repository, add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` under
   *Settings > Secrets and variables > Actions*.
5. If the code repository is private, create a fine-grained access token with read access to its contents and add it as
   `JOB_BOT_TOKEN`.
6. Start the first run under *Actions > Job bot > Run workflow*.
