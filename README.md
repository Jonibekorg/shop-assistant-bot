# Shop Assistant Bot

[![CI](https://github.com/Jonibekorg/shop-assistant-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/Jonibekorg/shop-assistant-bot/actions/workflows/ci.yml)

A Telegram assistant for a small clothing shop. The owner writes a plain sentence in Uzbek or
Russian, such as "2 ta ko'k ko'ylak M sotildi" ("sold 2 blue shirts, size M"). The bot shows a card
with the product, quantity and total, and the sale is recorded only after the owner taps **Confirm**.

**The LLM never writes to the shop's records.** It can only propose an action. Validation,
confirmation and the write itself are ordinary, tested code.

## How it works

```mermaid
flowchart LR
    owner([Owner]) <--> bot[Telegram bot<br>aiogram]
    bot -->|message| api[FastAPI]
    api --> agent[Agent loop] <--> llm[Gemini]
    agent -->|read tools| db[(PostgreSQL)]
    agent -->|propose tools| pending[(pending_actions)]
    bot -->|button tap, no LLM| confirm[Confirm service]
    confirm -->|locks and re-checks| pending
    confirm -->|one transaction| db
```

1. The bot forwards the message to the API.
2. The model picks a tool. Read tools return stock, reports or recent cards. `propose_*` tools save a
   row in `pending_actions`.
3. Code builds the card from the database, so the owner sees exactly what will be saved.
4. The button goes straight to the confirm service, which re-checks stock and price under a row lock
   and writes everything in one transaction.

### Design choices

| Risk | What the code does |
|---|---|
| The button is tapped twice, or two taps race | `SELECT … FOR UPDATE` plus a `UNIQUE` constraint: one sale is written |
| Stock would go negative | Checked in the service at confirm time and by a database `CHECK` |
| The price changed after the card was shown | The sale is not written, and the card says why |
| "Blue shirt" matches three sizes | The bot asks. If the model adds a size or color the owner never mentioned, code rejects it |
| The model invents a total | Totals, reports and cards are produced by code, never by the model |
| A stranger finds the bot | Only listed Telegram IDs are served, and the API checks this as well as the bot |

The tool-calling loop is written by hand in [app/agent/loop.py](app/agent/loop.py), without an agent
framework.

## Evaluation

50 requests, half Uzbek and half Russian, were sent through the same code path the bot uses, with
`gemini-3.1-flash-lite`. They include typos, Uzbek in Cyrillic, ambiguous products, insufficient
stock and off-topic messages. A request passes if the tool, arguments, clarifying question and card
are all correct.

| Set | Uzbek | Russian | Total |
|---|---|---|---|
| Open set, first run | 16/17 | 16/17 | 32/34 (94%) |
| Open set, after fixes | 17/17 | 17/17 | 34/34 (100%) |
| Held-out set, run once | 8/8 | 8/8 | 16/16 (100%) |

Read these numbers with care:

- The sets are small and each request was asked once. In the held-out set, one request is worth 12.5
  points per language.
- The open set's second run came after fixing the failures seen in the first.
- The held-out set covers 8 of the 14 categories. Price changes and insufficient stock, for example,
  appear only in the open set.
- The wording and language of the replies were not graded.
- The requests were written by an AI assistant, not collected from real shop owners.

Every request and reply is in [evals/results](evals/results) (in Uzbek).

## Run it with Docker

You need Docker, a bot token from [@BotFather](https://t.me/BotFather), a
[Gemini API key](https://aistudio.google.com/apikey) and your numeric Telegram ID.

```bash
git clone https://github.com/Jonibekorg/shop-assistant-bot.git
cd shop-assistant-bot
cp .env.example .env
```

Fill in these values in `.env`:

| Variable | Value |
|---|---|
| `POSTGRES_PASSWORD` | Any new password. Put it in single quotes if it has special characters |
| `API_SECRET` | At least 32 random characters, shared by the bot and the API |
| `ALLOWED_TELEGRAM_IDS` | Your Telegram ID, or several separated by commas |
| `GEMINI_API_KEY` | Your Gemini key |
| `BOT_TOKEN` | Your bot token |

Then start everything:

```bash
docker compose up --build
```

This starts PostgreSQL, applies migrations, adds 24 made-up products, and runs the API and the bot.
Send your bot a message to try it. `docker compose down` stops it and keeps the data.

The database password is set on the first start. Changing it in `.env` later does not change it in the
existing database.

Only one process can poll a bot token at a time, so stop any other copy of the bot first. On Gemini's
free tier Google may use your requests to improve its products, so don't enter real customer data.

## Run it without Docker

This needs Python 3.12 and a local PostgreSQL. Also set `DATABASE_URL` and `TEST_DATABASE_URL` in
`.env`. The commands are for PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m app.db.create
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m uvicorn app.api.main:create_app --factory
.\.venv\Scripts\python.exe -m bot   # in a second terminal
```

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

The tests run against a real PostgreSQL database, because SQLite cannot reproduce its row locks. The
model and Telegram are replaced with fakes, so no keys are needed and no quota is used. CI runs the
same tests, and also builds the image and starts the API from a clean checkout.

`python -m evals` calls the real model and uses API quota.

## Project layout

| Path | Contents |
|---|---|
| `bot/` | Telegram bot, talks only to the API |
| `app/api/` | FastAPI routes and access checks |
| `app/agent/` | Tools, prompt and the tool-calling loop |
| `app/llm/` | Gemini adapter and a fake model for tests |
| `app/services/` | Business rules, with no knowledge of the LLM |
| `app/db/`, `migrations/` | Tables, sample products, Alembic migrations |
| `evals/` | Evaluation set, scoring and results |

## Known limitations

- Cards and reports are always in Uzbek, even when the owner writes in Russian.
- If the owner corrects a quantity, the old card stays open. The new card warns about it, but both can
  still be confirmed.
- Some free-tier Gemini requests hang. The app retries once, then asks the owner to try again.
- It serves one shop. There is no voice input, payment handling or web panel.

Code comments and the docs in `docs/` are in Uzbek.
