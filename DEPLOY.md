# 24/7 free hosting (Oracle Cloud Always Free VM)

GitHub Pages cannot run this app (it needs a Python server + WebSocket + Telegram session).
The only truly free 24/7 option is an always-on VM. Oracle Cloud has an "Always Free" tier.

## What you need
- An Oracle Cloud account (asks for a card for identity verification; not charged on free tier).
- Your `.env` values: `TG_API_ID`, `TG_API_HASH`, `TG_SESSION`, `SITE_PASSWORD`, `SECRET_KEY`, `BOT_USERNAME`.

## Deploy (Ubuntu VM)
1. Create an Always Free Ampere VM (Ubuntu) and open inbound TCP port 8000 (or use port 80).
2. SSH into the VM and install Docker:
   ```bash
   sudo apt update && sudo apt install -y docker.io git
   sudo systemctl enable --now docker
   ```
3. Clone and run:
   ```bash
   git clone https://github.com/virensheoran/information-relay.git
   cd information-relay
   cp .env.example .env
   nano .env   # fill in your values
   sudo docker build -t information .
   sudo docker run -d --restart unless-stopped --name information -p 80:8000 --env-file .env information
   ```
4. Open `http://YOUR_VM_IP` and log in with `SITE_PASSWORD`.

## Notes
- Keep the site password private: anyone who can log in can send messages as your Telegram account.
- If Telegram logs the session out, run `python -m app.login` locally to get a new `TG_SESSION`, then update `.env` on the VM and restart the container.
- For HTTPS + a domain, put Caddy/Nginx in front (optional).
