"""
Swimming Assistance Form Automation
GUI + Playwright automation integrated.
"""

import sys, os

# Set Playwright browser path before importing playwright
if getattr(sys, "frozen", False):
    # Running as .exe — browsers are next to the executable
    _base = os.path.join(os.path.dirname(sys.executable), "_internal")
else:
    # Running as script
    _base = os.path.dirname(os.path.abspath(__file__))

os.environ["PLAYWRIGHT_BROWSERS_PATH"] = os.path.join(_base, "playwright_browsers")

import logging, json, asyncio, urllib.request, threading
import customtkinter as ctk
from datetime import datetime
from typing import Any, Literal
from enum import Enum
from dotenv import load_dotenv
from playwright.async_api import async_playwright, ViewportSize
from collections import namedtuple

# ── Constants ─────────────────────────────────────────────────────────────────

DATA_FILE = "user_data.json"
FONT_FAMILY = "Reddit Sans"
CARD_COLOR = "#FFF0B3"
WHITE = "#ffffff"

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


# ── Settings ──────────────────────────────────────────────────────────────────

DefaultSettingValue = namedtuple(
    "DefaultSettingValue", ["id", "default_value", "required"]
)


class DefaultSetting(Enum):
    FORM_URL = DefaultSettingValue(1, None, True)
    HEADLESS = DefaultSettingValue(2, True, False)
    NTFY_URL = DefaultSettingValue(3, None, True)
    NTFY_TOPIC = DefaultSettingValue(4, None, True)
    LOGS_DIR = DefaultSettingValue(5, "logs", False)
    DEFAULT_TIMEOUT = DefaultSettingValue(6, 1000, False)
    EXECUTION_TIMEOUT = DefaultSettingValue(7, 240, False)


class Setting:
    FORM_URL = "FORM_URL"
    HEADLESS = "HEADLESS"
    NTFY_URL = "NTFY_URL"
    NTFY_TOPIC = "NTFY_TOPIC"
    LOGS_DIR = "LOGS_DIR"
    DEFAULT_TIMEOUT = "DEFAULT_TIMEOUT"
    EXECUTION_TIMEOUT = "EXECUTION_TIMEOUT"


class Icons:
    SUCCESS = "✅"
    FAILED = "❌"


class SettingRequiredError(Exception):
    pass


def load_env_setting(name: str, required: bool = False, or_: str = "") -> str:
    value = os.getenv(name)
    if value is None and required:
        raise SettingRequiredError(
            f"Setting {name} is required. Add it to your .env file!"
        )
    if value is None:
        return or_
    return value


def load_settings() -> dict[str, str]:
    load_dotenv()
    return {
        s.name: load_env_setting(
            s.name, required=s.value.required is None, or_=str(s.value.default_value)
        )
        for s in DefaultSetting
    }


def setup_logging(logs_dir: str) -> logging.Logger:
    os.makedirs(logs_dir, exist_ok=True)
    log_file = f"{logs_dir}/execution_{datetime.now().strftime('%Y%m%d')}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    return logging.getLogger(__name__)


# ── Data helpers ──────────────────────────────────────────────────────────────


def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {}


def save_data(data: dict):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


# ── Notification ──────────────────────────────────────────────────────────────


def send_notification(message: str, icon: str = Icons.SUCCESS):
    url = settings[Setting.NTFY_URL]
    topic = settings[Setting.NTFY_TOPIC]
    payload = json.dumps(
        {
            "topic": topic,
            "title": f"{icon} Auto Form Automation",
            "message": message,
            "priority": 3,
        }
    ).encode()
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status
    except Exception as e:
        logger.error(f"Notification error: {e}")


# ── Automation ────────────────────────────────────────────────────────────────


def check_nullity(obj: Any) -> Any:
    if obj is None:
        raise TypeError("Required element not found on page.")
    return obj


async def fill_form(config: dict):
    headless = settings[Setting.HEADLESS] == "True"
    form_url = settings[Setting.FORM_URL]
    default_timeout = int(settings[Setting.DEFAULT_TIMEOUT])

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        viewport = None if headless else ViewportSize(width=800, height=700)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            viewport=viewport,
            locale="es-ES",
            timezone_id="America/Bogota",
        )
        page = await context.new_page()

        logger.info(f"Navigating to the form")
        await page.goto(form_url)
        await page.wait_for_load_state("networkidle")

        start_btn = page.get_by_role("button", name="Empezar ahora")
        if await start_btn.count() > 0:
            await start_btn.click()
            await page.wait_for_timeout(300)

        questions = await page.query_selector_all(
            'div[data-automation-id="questionItem"]'
        )

        # 1. Name
        name_field = check_nullity(
            await questions[0].query_selector('input[data-automation-id="textInput"]')
        )
        await name_field.fill(config.get("full_name", ""))
        await page.wait_for_timeout(default_timeout)

        # 2. Role
        role_option = check_nullity(
            await questions[1].query_selector('input[value="ESTUDIANTE"]')
        )
        await role_option.click()
        await page.wait_for_timeout(default_timeout)

        questions = await page.query_selector_all(
            'div[data-automation-id="questionItem"]'
        )

        # 3. Student code
        code_field = check_nullity(
            await questions[2].query_selector('input[data-automation-id="textInput"]')
        )
        await code_field.fill(config.get("student_code", ""))
        await page.wait_for_timeout(default_timeout)

        # 4. Level
        level_option = check_nullity(
            await questions[3].query_selector('input[value="FORMATIVO"]')
        )
        await level_option.click()
        await page.wait_for_timeout(default_timeout)

        # 5. Date
        date_field = check_nullity(
            await questions[4].query_selector('input[type="text"]')
        )
        await date_field.fill(datetime.now().strftime("%m/%d/%Y"))
        await page.wait_for_timeout(default_timeout)

        # 6. Sport
        sport_option = check_nullity(
            await questions[5].query_selector('input[value="NATACIÓN"]')
        )
        await sport_option.click()
        await page.wait_for_timeout(default_timeout)

        # 7. Assisted
        assisted_option = check_nullity(
            await questions[6].query_selector('input[value="NO"]')
        )
        await assisted_option.click()
        await page.wait_for_timeout(default_timeout)

        # 8. Weekly topics
        topics_field = check_nullity(
            await questions[7].query_selector('input[data-automation-id="textInput"]')
        )
        await topics_field.fill(config.get("week_topic", ""))
        await page.wait_for_timeout(default_timeout)

        # 9. Ratings
        rating_inputs = await questions[8].query_selector_all(
            'input[data-choice-id="2"]'
        )
        for el in rating_inputs:
            await el.click()
            await page.wait_for_timeout(200)

        # Submit
        submit_btn = await page.query_selector(
            'button[data-automation-id="submitButton"]'
        )
        if submit_btn:
            await submit_btn.click()
            logger.info("Form submitted successfully.")
            send_notification("Form successfully submitted", Icons.SUCCESS)

        await page.wait_for_timeout(2000)
        await browser.close()


async def run_automation(config: dict):
    logger.info("Starting automation")
    execution_timeout = int(settings[Setting.EXECUTION_TIMEOUT])
    try:
        await asyncio.wait_for(fill_form(config), timeout=execution_timeout)
    except asyncio.TimeoutError:
        logger.error(f"Timeout: exceeded {execution_timeout // 60} minutes.")
        send_notification("Automation Timeout Error", "⚠️")
        raise
    except TypeError as e:
        logger.error(f"Required object is none: {e}")
        send_notification("Required object is none", Icons.FAILED)
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        send_notification(f"Error: {str(e)[:50]}", Icons.FAILED)
        raise
    finally:
        logger.info("Ending automation")


# ── GUI helpers ───────────────────────────────────────────────────────────────


def make_font(size, weight: Literal["normal", "bold"] = "normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def build_card(parent):
    card = ctk.CTkFrame(parent, fg_color=CARD_COLOR, corner_radius=20)
    card.pack(padx=30, pady=30, fill="both", expand=True)
    return card


def add_header(card, title, subtitle):
    ctk.CTkLabel(
        card, text=title, font=make_font(22, "bold"), text_color="#1a1a1a", anchor="w"
    ).pack(anchor="w", padx=24, pady=(24, 0))
    ctk.CTkLabel(
        card, text=subtitle, font=make_font(13), text_color="#888888", anchor="w"
    ).pack(anchor="w", padx=24, pady=(2, 16))


def add_field(card, label_text):
    ctk.CTkLabel(
        card, text=label_text, font=make_font(14), text_color="#1a1a1a", anchor="w"
    ).pack(anchor="w", padx=24)
    entry = ctk.CTkEntry(
        card,
        placeholder_text="Enter your answer here",
        height=48,
        corner_radius=24,
        border_width=1,
        border_color="#dddddd",
        fg_color=WHITE,
        font=make_font(13),
    )
    entry.pack(fill="x", padx=24, pady=(6, 14))
    return entry


def add_button(parent, text, command):
    return ctk.CTkButton(
        parent,
        text=text,
        height=44,
        corner_radius=24,
        fg_color=WHITE,
        text_color="#1a1a1a",
        hover_color="#f0f0f0",
        border_width=1,
        border_color="#cccccc",
        font=make_font(13),
        command=command,
    )


def shake(window):
    x, y = window.winfo_x(), window.winfo_y()
    for dx in [8, -8, 6, -6, 4, -4, 0]:
        window.geometry(f"+{x + dx}+{y}")
        window.update()
        window.after(30)


# ── Window: Initial data ──────────────────────────────────────────────────────


class InitialDataForm(ctk.CTk):
    def __init__(self, on_done):
        super().__init__()
        self.on_done = on_done
        self.title("Swimming Assistance Form Automation")
        self.geometry("480x420")
        self.resizable(False, False)
        self.configure(fg_color=WHITE)
        card = build_card(self)
        add_header(card, "Enter your initial data", "You only fill this once")
        self.name_entry = add_field(card, "Full name")
        self.code_entry = add_field(card, "Student code")
        add_button(card, "OK", self._submit).pack(anchor="w", padx=24, pady=(0, 24))

    def _submit(self):
        name = self.name_entry.get().strip()
        code = self.code_entry.get().strip()
        if not name or not code:
            shake(self)
            return
        data = load_data()
        data.update({"full_name": name, "student_code": code})
        save_data(data)
        self.destroy()
        self.on_done(data)


# ── Window: Week topic ────────────────────────────────────────────────────────


class WeekTopicForm(ctk.CTk):
    def __init__(self, on_done, data):
        super().__init__()
        self.on_done = on_done
        self.data = data
        self.title("Swimming Assistance Form Automation")
        self.geometry("480x320")
        self.resizable(False, False)
        self.configure(fg_color=WHITE)
        card = build_card(self)
        add_header(card, "Enter week topic", "You only fill this once a week")
        self.topic_entry = add_field(card, "Week topic")
        add_button(card, "OK", self._submit).pack(anchor="w", padx=24, pady=(0, 24))

    def _submit(self):
        topic = self.topic_entry.get().strip()
        if not topic:
            shake(self)
            return
        self.data["week_topic"] = topic
        save_data(self.data)
        self.destroy()
        self.on_done(self.data)


# ── Window: Dashboard ─────────────────────────────────────────────────────────


class Dashboard(ctk.CTk):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.title("Swimming Assistance Form Automation")
        self.geometry("480x360")
        self.resizable(False, False)
        self.configure(fg_color=WHITE)
        self._build_ui()

    def _build_ui(self):
        card = build_card(self)
        add_header(card, "Your info", "This is being used currently to fill your form")

        for label, key in [
            ("Full name", "full_name"),
            ("Student code", "student_code"),
            ("Week topic", "week_topic"),
        ]:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=24, pady=3)
            ctk.CTkLabel(
                row, text=label, font=make_font(14), text_color="#1a1a1a", anchor="w"
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=self.data.get(key, ""),
                font=make_font(14),
                text_color="#555555",
                anchor="e",
            ).pack(side="right")

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(anchor="w", padx=6, pady=(20, 24))

        self.send_btn = add_button(btn_row, "Send form", self._on_send)
        self.send_btn.pack(side="left", padx=(0, 3))
        add_button(btn_row, "Edit week topic", self._edit_topic).pack(
            side="left", padx=(0, 3)
        )
        add_button(btn_row, "Edit data", self._edit_data).pack(side="left")

    def _on_send(self):
        self.send_btn.configure(text="Sending...", state="disabled")
        threading.Thread(target=self._run_in_thread, daemon=True).start()

    def _run_in_thread(self):
        try:
            asyncio.run(run_automation(self.data))
            self.after(
                0, lambda: self.send_btn.configure(text="Done ✅", state="disabled")
            )
        except Exception:
            self.after(
                0, lambda: self.send_btn.configure(text="Failed ❌", state="normal")
            )

    def _edit_topic(self):
        self.destroy()
        WeekTopicForm(
            on_done=lambda d: Dashboard(d).mainloop(), data=self.data
        ).mainloop()

    def _edit_data(self):
        self.destroy()

        def after_initial(d):
            WeekTopicForm(
                on_done=lambda d2: Dashboard(d2).mainloop(), data=d
            ).mainloop()

        InitialDataForm(on_done=after_initial).mainloop()


# ── Entry point ───────────────────────────────────────────────────────────────


def start_app():
    data = load_data()

    if not data.get("full_name") or not data.get("student_code"):

        def after_initial(d):
            WeekTopicForm(
                on_done=lambda d2: Dashboard(d2).mainloop(), data=d
            ).mainloop()

        InitialDataForm(on_done=after_initial).mainloop()

    elif not data.get("week_topic"):
        WeekTopicForm(on_done=lambda d: Dashboard(d).mainloop(), data=data).mainloop()

    else:
        Dashboard(data).mainloop()


if __name__ == "__main__":
    settings = load_settings()
    logger = setup_logging(settings[Setting.LOGS_DIR])
    start_app()
