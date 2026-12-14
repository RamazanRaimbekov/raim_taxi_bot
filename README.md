
# Telegram Taxi Ordering Bot

Asynchronous Telegram bot for ordering taxis, built with **Python**, **aiogram 3.x**, and **aiosqlite** (SQLite). Supports three user roles (passenger, driver, admin) and bilingual localization (**Uzbek** and **Russian**).

## Features

- **Passenger flow:** Registration with phone contact sharing, language selection (`uz` / `ru`), taxi ordering with pickup/dropoff locations, notes, tariff selection, distance calculation, and order history.
- **Driver flow:** Real-time order notifications, accepting orders, and updating ride statuses.
- **Admin panel (`/admin`):** View statistics, browse recent orders, and add new drivers via FSM.
- **Modular architecture:** Separated handlers, database layer, keyboards, FSM states, and localization strings.

## Tech Stack

- Python 3.12+
- `aiogram >= 3.0.0`
- `aiosqlite` (SQLite)
- `python-dotenv`

## Project Structure

```text
raim_taxi_bot/
├── bot.py              # Entry point, handlers, and FSM logic
├── config.py           # Environment-based configuration
├── database.py         # Async SQLite initialization and queries
├── keyboards.py        # Reply and inline keyboards
├── locales.py          # Uzbek and Russian localization strings
├── states.py           # FSM state groups
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
└── .gitignore          # Ignored files (.env, *.db, .venv, .idea, __pycache__)
```

## Setup & Run

1. Clone the repository and enter the project folder:
   ```bash
   git clone <your-repo-url>
   cd raim_taxi_bot
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file from `.env.example` and add your credentials:
   ```env
   BOT_TOKEN=your_telegram_bot_token_here
   ADMIN_IDS=123456789
   ```

5. Start the bot:
   ```bash
   python bot.py
   ```
