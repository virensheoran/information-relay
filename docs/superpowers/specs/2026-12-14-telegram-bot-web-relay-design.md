# Information — Telegram bot web relay (short design)

Date: 2026-12-14
Status: awaiting approval

## Intent

One person cannot use Telegram (no suitable device / too fiddly) but wants to chat
with an AI assistant bot. Give them a plain web chat page that talks to that bot on
their behalf, run for free on the owner's own PC.

## Goals

- Single password-protected chat page, usable on desktop and phone browsers.
- Owner's Telegram account is logged in once (phone code + 2FA) and then runs
  headless; no Telegram app needs to be open afterwards.
- Messages typed on the page are sent to the configured bot by that session, and
  every reply the bot sends is streamed back and appended to the page live.
- Bot handle, password and session secret live in config, not in code.
- Zero running cost: the app runs on the owner's PC and is exposed with a free
  Cloudflare Tunnel.
- One command (or one double-click) starts the server and the tunnel together.

## Non-goals

- Multiple users, sign-ups, or per-visitor Telegram accounts.
- Sending media, files, inline keyboards or payments in v1 (shown as a placeholder).
- Talking to more than one bot at a time (the handle is one config line; swapping
  it is an edit + restart).
- A native mobile app.

## Anti-goals

- Becoming a public or shared lookup service for other people's data.
- High enough message volume to get the account flagged.
- Storing the person's messages longer than the live page needs.

## Constraints

- Relaying to a bot the owner does not run is against Telegram's terms for user
  accounts; the account can be logged out or banned. Volume stays at one person.
- The PC must stay awake while the site is in use (sleep disabled).
- Free tunnel = public URL; the page password is the only gate, so it must be strong.
- Host is Windows.

## Approaches considered

1. **Bot API (webhook) — rejected.** Requires the bot's token, which only the bot's
   owner has.
2. **One Telegram account per visitor — rejected.** Needs a phone number and SMS
   code per visitor and multiplies ban risk.
3. **Single owner user-session + mirrored chat (chosen).** One login, one chat,
   replies appended as they arrive. No question/answer matching needed because
   there is one conversation.

## How it works

- Python 3.11+, Telethon for the user session, FastAPI + uvicorn for the web app.
- On first run a small login script asks for phone, code and 2FA password, then
  writes a session string to `.env`. Later runs reconnect from that string.
- The server holds one Telethon client, listens for new messages in the bot chat,
  and pushes them to the page over a WebSocket.
- The page authenticates with a password (signed cookie), shows the chat, posts
  new messages to the server, and renders incoming messages.
- `cloudflared` exposes `localhost:8000` through a named free tunnel; a start
  script launches both and keeps them alive while the PC is on.

## Files

```
app/
  main.py          FastAPI app, password gate, WebSocket
  telegram.py      Telethon client, send + listen
  login.py         one-time interactive login -> session string
  templates/chat.html
  static/app.js, style.css
config.py / .env   bot handle, password, session string
start.ps1          launches server + tunnel
docs/...           this design
```

## Risks and handling

- Session logged out by Telegram -> re-run `login.py`.
- Bot changes or goes offline -> replies simply stop; page shows connection state.
- PC sleeps or restarts -> site offline, auto-restarts when the script runs again.

## Left to the builder

Implementation details, styling, error handling, and the exact tunnel setup steps.
