# Permanent hosting on Render (no card, no PC)

This app needs a Python server, a WebSocket, and a saved Telegram session, so it cannot
run on GitHub Pages. The permanent copy is a free Render web service. Oracle Cloud
remains a fallback if you later get a card, but Render needs none and your PC can stay
off.

## Before you start

- Create a free Render account at <https://dashboard.render.com/register> with
  **Sign in with GitHub** — no card, no payment method, no phone verification.
- The existing public repo: `https://github.com/virensheoran/information-relay`.
- The local `.env` from this PC, which already holds the bot handle, site password,
  API credentials, and Telegram session. **never commit** it or paste its values into
  any repo file; they go only into Render's private variables.

## 1. Create the service

1. In the Render dashboard click **New** → **Web Service**.
2. Select the `virensheoran/information-relay` repo and click **Connect**.
3. Name: `information-relay`.
4. Runtime: **Docker** (Render detects the existing `Dockerfile`).
5. Branch: `master`.
6. Plan: **Free** (0.1 CPU / 512 MB, no card).
7. Do not change the build or start command; the Dockerfile's `CMD` binds `0.0.0.0`
   and reads Render's `PORT`.

## 2. Add environment variables

Add exactly these six variables in Render's **Environment** section, copying each value
from the local `.env`:

- `BOT_USERNAME`
- `SITE_PASSWORD`
- `TG_SESSION`
- `TG_API_ID`
- `TG_API_HASH`
- `SECRET_KEY`

They are private to the service. Do not put them in `docker-compose.yml`, `Caddyfile`,
or any file pushed to GitHub.

## 3. Deploy

Click **Create Web Service** and wait for the status to become **Live**. Your permanent
address is `https://information-relay.onrender.com`. It never expires and does not
change on restart. If Render assigns a different address because the name is taken,
use that address in the two checks below and update
`.github/workflows/keep-alive.yml` and this file to match before finishing.

## 4. Verify HTTPS

From this PC:

```powershell
curl -fsS https://information-relay.onrender.com/health
```

Expected output: `{"ok":true}`. Open the same address in Chrome: you must see the
padlock and the login screen, with no warning page.

## 5. Verify the relay

Open the site, enter `SITE_PASSWORD`, and confirm the banner says `connected`. Send a
test message, confirm it appears in Telegram with `@GrpAnOnYmOusOsInT_bot`, and confirm
the bot's reply appears in the web chat.

## 6. Keep it awake

Render's free plan stops a service after 15 minutes without traffic. This repo ships
`.github/workflows/keep-alive.yml`, which sends `curl -fsS` to `/health` every 5
minutes (`*/5 * * * *`) so the service stays warm. It uses no secrets and no card.

- Free allowance is 750 instance-hours per calendar month; staying up 24/7 uses about
  720 hours, so this fits. Check Render's usage page if you add other free services.
- GitHub disables scheduled workflows after **60 days** with no commits. Push any small
  commit at least every 60 days to keep the pings enabled.
- If a ping is late, the next visitor waits about one minute while Render wakes the
  service; bot replies during that minute are missed.

## 7. If Telegram logs the session out

A datacenter IP can trigger a one-time Telegram check. On this PC run:

```powershell
.\.venv\Scripts\python.exe -m app.login
```

Enter the phone code and 2FA when asked, then copy the printed session into Render's
`TG_SESSION` variable and redeploy. Repeat the relay check in step 5. Do not put the
new session in a tracked file.

## 8. Security warning

Anyone with the site password can send messages as your Telegram account. Keep the
password private and never share the `.env`, the session string, or Render's variables.
