# Swimming Assistance Form Automation

A desktop GUI application that automates filling a Microsoft Forms swimming assistance form using Playwright. Built with CustomTkinter for the interface and python-dotenv for configuration.

## Features

- GUI wizard that collects user data once and reuses it on every run
- Weekly topic form shown on each execution
- Dashboard showing saved data with one-click form submission
- Headless Playwright automation with configurable timeouts
- Push notifications via [ntfy.sh](https://ntfy.sh)
- Structured daily log files

## Requirements

- Python 3.11+
- Dependencies listed in `pyproject.toml`
- A `.env` file with the required settings (see below)

## Installation

```bash
# 1. Clone the repo
git clone https://github.com/amezqutiam/swimming-form-automation.git
cd swimming-form-automation

# 2. Create and activate a virtual environment
uv venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux

# 3. Install dependencies
uv sync

# 4. Install Playwright browsers
playwright install chromium

# 5. Copy and fill in the environment file
copy .env.example .env        # Windows
cp .env.example .env          # macOS / Linux
```

## Configuration

Edit your `.env` file:

```env
FORM_URL=https://forms.office.com/...
HEADLESS=True
NTFY_URL=https://ntfy.sh
NTFY_TOPIC=your-topic-name
LOGS_DIR=logs
DEFAULT_TIMEOUT=1000
EXECUTION_TIMEOUT=240
```

| Variable            | Required | Default | Description                              |
|---------------------|----------|---------|------------------------------------------|
| `FORM_URL`          | ✅       | —       | Full URL of the Microsoft Form           |
| `HEADLESS`          | —        | `True`  | Run browser invisibly                    |
| `NTFY_URL`          | ✅       | —       | ntfy.sh server URL                       |
| `NTFY_TOPIC`        | ✅       | —       | ntfy.sh topic for push notifications     |
| `LOGS_DIR`          | —        | `logs`  | Directory where log files are saved      |
| `DEFAULT_TIMEOUT`   | —        | `1000`  | Milliseconds to wait between form steps  |
| `EXECUTION_TIMEOUT` | —        | `240`   | Max seconds before automation times out  |

## Usage

```bash
python main.py
```

### First run
1. **Initial data form** — enter your full name and student code (saved permanently)
2. **Week topic form** — enter this week's topic
3. **Dashboard** — review your info and click **Send form**

### Subsequent runs
The app skips straight to the week topic form, then shows the dashboard.

### Dashboard actions

| Button           | Action                                      |
|------------------|---------------------------------------------|
| Send form        | Launches the Playwright automation          |
| Edit week topic  | Re-opens the week topic form                |
| Edit data        | Re-opens both forms from scratch            |

## Project Structure

```
swimming-form-automation/
├── main.py              # Main application (GUI + automation)
├── user_data.json       # Saved user data (auto-generated, not committed)
├── .env                 # Environment variables (not committed)
├── .env.example         # Template for environment variables
├── pyproject.toml       # Python dependencies
├── tests/
│   ├── unit.py
├── logs/                # Auto-generated log files
└── README.md
```

## Running Tests

```bash
pytest tests/ -v
```

## Logs

Log files are written to the `logs/` directory, named by date:

```
logs/execution_20260316.log
```

## License

MIT