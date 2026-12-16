# 24/7 permanent hosting (Oracle Cloud Always Free VM)

GitHub Pages cannot run this app: it needs a Python server, a WebSocket, and a saved
Telegram session. The permanent setup runs the app on an always-on Oracle Always Free
VM. Nothing runs from the owner's PC.

## Before you start

- **Oracle Cloud account (owner only).** Oracle asks for a card for identity
  verification; nothing is charged while the account stays inside the Always Free
  tier. Do not upgrade the account.
- **Free DuckDNS account** for a stable hostname (no card needed). Pick a subdomain,
  for example `information-relay-viren.duckdns.org`.
- The local `.env` from this PC — it already holds the bot handle, site password,
  API credentials and Telegram session. Never commit it or paste its values into a
  repo file.

## 1. Create the VM

In Oracle Cloud, create an **Always Free Ampere A1** instance running **Ubuntu 24.04**:

- Region: `ap-mumbai-1`. If Ampere capacity is unavailable there, use
  `ap-singapore-1` instead.
- Shape: Ampere A1, 1 OCPU / 6 GB (already more than this app needs).
- Add your SSH public key when prompted. SSH user is `ubuntu`.

## 2. Reserve a static IP

In the Oracle networking section, reserve one of the free static public IPs and
attach it to the VM. This keeps the hostname valid forever.

## 3. Open the ports

In the VM's VCN security list, add an ingress rule for TCP **80** and **443** from
`0.0.0.0/0`. No other port is exposed; the app's 8000 stays inside the container
network.

## 4. Install Docker on the VM

```bash
sudo apt update && sudo apt install -y docker.io git
sudo systemctl enable --now docker
```

## 5. Get the code

```bash
git clone https://github.com/virensheoran/information-relay.git ~/information-relay
cd ~/information-relay
```

## 6. Copy the secrets to the VM

From the Windows PC (replace `<VM-IP>` with the reserved IP):

```powershell
scp .env ubuntu@<VM-IP>:~/information-relay/.env
```

On the VM, add the hostname to that `.env` (replace with your own DuckDNS name):

```bash
printf '\nDOMAIN=information-relay-viren.duckdns.org\n' >> ~/information-relay/.env
```

Check that the secrets arrived without printing them:

```bash
grep -c '^TG_SESSION=' ~/information-relay/.env   # must print 1
git -C ~/information-relay ls-files .env          # must print nothing
```

## 7. Point DuckDNS at the VM

In DuckDNS, set the subdomain's A record to the reserved VM IP.

## 8. Allow the ports on the VM itself

```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

## 9. Start the stack

```bash
cd ~/information-relay
docker compose up -d --build
docker compose ps          # app and caddy must both be Up
curl -fsS -k https://<VM-IP>/health
```

Caddy obtains a certificate on the first HTTPS request to the DuckDNS name.

## 10. Verify HTTPS

From the PC:

```powershell
curl -fsS https://information-relay-viren.duckdns.org/health
```

Expected: `{"ok":true}`. Open the same URL in a browser and confirm the padlock and
no warning page before the login screen.

## 11. Verify the relay

Open the site, enter `SITE_PASSWORD`, confirm the banner says `connected`, and send a
test message. Confirm it appears in Telegram with `@GrpAnOnYmOusOsInT_bot` and that
the bot's reply appears in the web chat.

## If Telegram logs the session out

A datacenter IP can trigger a one-time Telegram check. The owner must supply the
phone code and 2FA; run this on the VM with the owner present:

```bash
docker compose run --rm app python -m app.login
```

Put the printed session into `TG_SESSION=` in `~/information-relay/.env` with
`nano ~/information-relay/.env`, then:

```bash
docker compose restart app
```

Repeat the relay check in step 11.

## After a VM reboot

Both containers are set to `restart: unless-stopped`, so they should return on their
own. Confirm:

```bash
cd ~/information-relay && docker compose ps
curl -fsS https://information-relay-viren.duckdns.org/health
```

## Security warning

Anyone with the site password can send messages as your Telegram account. Keep the
password private and do not share the `.env` or the session string.
