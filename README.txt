PUMP.FUN TELEGRAM SCANNER — STARTER

Ce face:
- Ascultă fluxul PumpPortal subscribeNewToken.
- Trimite în Telegram o alertă când detectează un token nou.
- /start activează alertele pentru chatul tău; /status verifică botul.
- Nu cumpără/vinde și nu cere seed phrase sau chei de portofel.

Limitări importante:
- Versiunea aceasta detectează lansări noi. NU calculează volum, număr de cumpărători,
  distribuția holderilor sau un scor de siguranță.
- PumpPortal indică faptul că subscribeNewToken este gratuit.
- Fluxurile subscribeTokenTrade / subscribeAccountTrade sunt taxate și, conform
  documentației curente, necesită API key și portofel conectat cu cel puțin 0.02 SOL.
- Niciun scor sau filtru nu poate garanta că un token este sigur sau profitabil.

DEPLOY PE RENDER:
1. Creează un repository GitHub nou, de exemplu pumpfun-telegram-scanner.
2. Încarcă în rădăcina repository-ului cele trei fișiere: main.py, requirements.txt, render.yaml.
3. În Render: New + > Blueprint, conectează repository-ul GitHub și aplică Blueprint-ul.
   Alternativ, creează un Background Worker și setează:
   Build command: pip install -r requirements.txt
   Start command: python main.py
4. În Environment setează TELEGRAM_BOT_TOKEN cu tokenul primit de la BotFather.
   Nu îl introduce în GitHub și nu îl trimite nimănui.
5. După deploy, deschide botul Telegram și trimite /start.
6. Verifică Render Logs pentru mesajul "Subscribed to new token events".

COST / DISPONIBILITATE:
- Render Background Workers necesită un plan plătit pentru funcționare continuă.
  Planurile gratuite Render nu oferă worker permanent 24/7. Verifică prețul afișat
  înainte să confirmi orice abonament.
