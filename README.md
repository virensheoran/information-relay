# Information

A small password-protected web chat that relays messages to a Telegram bot through
a saved Telegram user session, and shows the bot's replies live.

The permanent copy runs on Render's free web service at
`https://information-relay.onrender.com`, with no card and no PC required; see
`DEPLOY.md`. The instructions below are for running and changing a local copy on this
PC.

## One-time setup

1. Install Python 3.11+ and `cloudflared` (Windows: `winget install Cloudflare.cloudflared`).
2. Create the virtual environment and install dependencies:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill it in:
   - `BOT_USERNAME` — the bot to talk to.
   - `SITE_PASSWORD` — the password for the web page (make it long).
   - `SECRET_KEY` — any long random string.
   - `TG_API_ID` / `TG_API_HASH` — from <https://my.telegram.org> (API development tools).
4. Log in once (asks for your phone, the code Telegram sends, and your 2FA password):

   ```powershell
   .\.venv\Scripts\python.exe -m app.login
   ```

   Copy the printed string into `TG_SESSION` in `.env`. After this your Telegram app
   can be closed; the server keeps the session.

5. Stop Windows from sleeping: Settings → System → Power → Screen and sleep → set
   sleep to **Never** while plugged in.

## Run

```powershell
.\start.ps1
```

Or double-click `start.bat`, which bypasses the Windows script policy for you. If
`.\start.ps1` is blocked by the execution policy, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

The console prints a local URL and a `https://…trycloudflare.com` public URL.
Open the public URL, enter `SITE_PASSWORD`, and chat. The tunnel URL changes every
restart of the quick tunnel; it is only for local testing. The permanent address is
described in `DEPLOY.md`.

## Notes

- Swapping the bot is one line in `.env` (`BOT_USERNAME`) plus a restart.
- The PC must stay awake while the site is in use.
- If the session is logged out by Telegram, run `python -m app.login` again.
- Text only for now: photos, stickers, and buttons appear as `[unsupported message]`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
