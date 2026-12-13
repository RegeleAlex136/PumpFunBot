import asyncio
import json
import logging
import os
import time
from urllib.parse import quote

import aiohttp
import websockets

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("pump-scanner")

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
PUMPPORTAL_API_KEY = os.getenv("PUMPPORTAL_API_KEY", "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
PUMP_WS = "wss://pumpportal.fun/api/data"
SEEN_TTL_SECONDS = 60 * 60 * 6
seen = {}


def token_fields(event):
    mint = event.get("mint") or event.get("tokenAddress") or ""
    name = event.get("name") or "Unknown"
    symbol = event.get("symbol") or "?"
    market_cap_sol = event.get(" marketCapSol") or event.get("marketCapSol")
    return mint, name, symbol, market_cap_sol


def pump_link(mint):
    return f"https://pump.fun/coin/{quote(mint, safe='')}"


async def telegram_call(session, method, payload):
    async with session.post(f"{TELEGRAM_API}/{method}", json=payload, timeout=30) as resp:
        data = await resp.json(content_type=None)
        if not data.get("ok"):
            log.warning("Telegram %s failed: %s", method, data)
        return data


async def send_message(session, chat_id, text):
    await telegram_call(session, "sendMessage", {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
    })


async def telegram_listener(session, chats):
    offset = None
    while True:
        try:
            params = {"timeout": 25}
            if offset is not None:
                params["offset"] = offset
            async with session.get(f"{TELEGRAM_API}/getUpdates", params=params, timeout=35) as resp:
                data = await resp.json(content_type=None)
            if not data.get("ok"):
                await asyncio.sleep(3)
                continue

            for update in data.get("result", []):
                offset = update["update_id"] + 1
                msg = update.get("message") or update.get("edited_message") or {}
                chat = msg.get("chat") or {}
                chat_id = chat.get("id")
                text = (msg.get("text") or "").strip().lower()
                if not chat_id:
                    continue
                chats.add(chat_id)
                if text in ("/start", "/help"):
                    await send_message(
                        session, chat_id,
                        "Pump.fun Scanner este activ. Vei primi alerte pentru tokenuri nou create.\\n"
                        "Comenzi: /start – activează alertele; /status – verifică scannerul.\\n\\n"
                        "Notă: o alertă nu este recomandare de cumpărare. Tokenurile pot fi scam sau ilichide."
                    )
                elif text == "/status":
                    await send_message(session, chat_id, "Scanner pornit. Monitorizez evenimentele de creare Pump.fun.")
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Telegram listener error")
            await asyncio.sleep(5)


async def pump_listener(session, chats):
    # subscribeNewToken is the free PumpPortal stream. Trade-level streams
    # are intentionally not enabled in this starter version.
    uri = PUMP_WS
    if PUMPPORTAL_API_KEY:
        uri += f"?api-key={quote(PUMPPORTAL_API_KEY, safe='')}"
    while True:
        try:
            log.info("Connecting to PumpPortal")
            async with websockets.connect(uri, ping_interval=20, ping_timeout=20, close_timeout=10) as ws:
                await ws.send(json.dumps({"method": "subscribeNewToken"}))
                log.info("Subscribed to new token events")
                async for raw in ws:
                    try:
                        event = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(event, dict):
                        continue
                    mint, name, symbol, market_cap_sol = token_fields(event)
                    if not mint or mint in seen:
                        continue
                    seen[mint] = time.time()
                    # Keep memory bounded.
                    now = time.time()
                    for key, stamp in list(seen.items()):
                        if now - stamp > SEEN_TTL_SECONDS:
                            seen.pop(key, None)

                    cap_line = f"Capitalizare inițială: {market_cap_sol} SOL\\n" if market_cap_sol is not None else ""
                    message = (
                        "🆕 TOKEN NOU DETECTAT PE PUMP.FUN\\n\\n"
                        f"Nume: {name}\\n"
                        f"Simbol: ${symbol}\\n"
                        f"Contract: {mint}\\n"
                        f"{cap_line}"
                        f"Link: {pump_link(mint)}\\n\\n"
                        "⚠️ Alertă de lansare, nu semnal de cumpărare. "
                        "În această versiune nu verificăm încă volumul, distribuția holderilor sau riscul contractului."
                    )
                    for chat_id in list(chats):
                        await send_message(session, chat_id, message)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("PumpPortal connection error; reconnecting in 5s")
            await asyncio.sleep(5)


async def main():
    chats = set()
    timeout = aiohttp.ClientTimeout(total=40)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        await asyncio.gather(
            telegram_listener(session, chats),
            pump_listener(session, chats),
        )


if __name__ == "__main__":
    asyncio.run(main())
