"""Visit a chatbot in a brand-new browser and save the network log (HAR file).

Every run starts a fresh browser with no cookies and no saved data, like a new private window.
    python collect.py https://chat.example --visit A
If the page asks "are you a robot?", the script stops and tells you. It never tries to get around it.
"""
import argparse
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REAL = Path(__file__).parent / "data" / "real"
ROBOT_CHECK_WORDS = ("captcha", "are you a robot", "verify you are human", "i'm not a robot")


def visit(url, name, message, wait, headless):
    REAL.mkdir(parents=True, exist_ok=True)
    har_path = REAL / f"visit_{name}.har"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(record_har_path=str(har_path))
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        time.sleep(wait)
        text = page.inner_text("body").lower()
        if any(word in text for word in ROBOT_CHECK_WORDS):
            context.close()
            browser.close()
            print(f"Visit {name}: the page shows a robot check. Stopped. Collect this visit by hand.")
            return False
        if message:
            box = page.locator("textarea, [contenteditable=true]").first
            if box.count():
                box.click()
                box.type(message, delay=40)
                page.keyboard.press("Enter")
                time.sleep(wait)
        context.close()  # this writes the HAR file
        browser.close()
    print(f"Visit {name}: saved {har_path}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="the chatbot's web address")
    parser.add_argument("--visit", required=True, choices=["A", "B", "C"])
    parser.add_argument("--message", default="hello, what is the weather like today",
                        help="what to type into the chat box (nothing private)")
    parser.add_argument("--wait", type=int, default=10, help="seconds to wait after loading and after typing")
    parser.add_argument("--headless", action="store_true", help="no visible window (for a Codespace)")
    args = parser.parse_args()
    return 0 if visit(args.url, args.visit, args.message, args.wait, args.headless) else 1


if __name__ == "__main__":
    sys.exit(main())
