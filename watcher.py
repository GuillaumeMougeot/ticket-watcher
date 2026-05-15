import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import async_playwright
from telegram import Bot

load_dotenv()

URL = os.getenv("URL")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

STATE_FILE = Path("state.json")

bot = Bot(token=BOT_TOKEN)


def load_state():
    if not STATE_FILE.exists():
        return {"seen": []}

    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {"seen": []}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


async def send_notification(message):
    await bot.send_message(
        chat_id=CHAT_ID,
        text=message,
        disable_web_page_preview=True,
    )


async def extract_tickets(page):
    tickets = []

    rows = page.locator("table.table tbody tr")
    count = await rows.count()

    for i in range(count):
        row = rows.nth(i)

        try:
            button = row.locator("a.btn")

            if await button.count() == 0:
                continue

            button_text = (
                await button.inner_text()
            ).strip().lower()

            # Ignore reserved tickets
            if "køb" not in button_text:
                continue

            href = await button.get_attribute("href")

            cells = row.locator("td")

            distance = (
                await cells.nth(0).inner_text()
            ).strip()

            start_group = (
                await cells.nth(1).inner_text()
            ).strip()

            extras = (
                await cells.nth(2).inner_text()
            ).strip()

            price = (
                await cells.nth(3).inner_text()
            ).strip()

            ticket_id = href.split("/")[-1]

            tickets.append({
                "id": ticket_id,
                "distance": distance,
                "start_group": start_group,
                "extras": extras,
                "price": price,
                "url": f"{URL.rstrip('/')}{href}",
            })

        except Exception as e:
            print(f"Error parsing row: {e}")

    return tickets


async def check_tickets():
    state = load_state()

    async with async_playwright() as p:
        browser = await p.chromium.launch_persistent_context(
            user_data_dir="./browser-data",
            headless=True,
        )

        page = await browser.new_page()

        print("Opening page...")

        await page.goto(
            URL,
            wait_until="networkidle",
            timeout=60000,
        )

        tickets = await extract_tickets(page)

        await browser.close()

    if not tickets:
        print("No purchasable tickets found.")
        return

    print(f"Found {len(tickets)} purchasable ticket(s).")

    new_tickets = []

    for ticket in tickets:
        if ticket["id"] not in state["seen"]:
            new_tickets.append(ticket)

    if not new_tickets:
        print("No new tickets.")
        return

    for ticket in new_tickets:
        message = f"""
🎟️ TICKET AVAILABLE

Distance: {ticket['distance']}
Start group: {ticket['start_group']}
Extras: {ticket['extras'] or 'None'}
Price: {ticket['price']}

Buy:
{ticket['url']}
""".strip()

        await send_notification(message)

        print(f"Notification sent for ticket {ticket['id']}")

        state["seen"].append(ticket["id"])

    # Keep state file small
    state["seen"] = state["seen"][-200:]

    save_state(state)


async def main():
    try:
        await check_tickets()

    except Exception as e:
        print(f"ERROR: {e}")


if __name__ == "__main__":
    asyncio.run(main())
