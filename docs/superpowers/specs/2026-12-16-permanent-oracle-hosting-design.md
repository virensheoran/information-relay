# Information — permanent 24/7 hosting on Oracle Always Free (design)

Date: 2026-12-16
Status: awaiting approval

## Intent

The relay currently lives on the owner's Windows PC behind temporary tunnels. Those
tunnels die, change address, and show a browser warning, so the person who needs the
chat cannot rely on the link. The owner wants **one permanent address** that works
24/7 without the PC and without a warning page. They chose Oracle Cloud's Always Free
VM as the host.

## Goals

- One stable public HTTPS URL that works 24/7, independent of the owner's PC.
- No interstitial warning page before the login screen.
- Same app behaviour as today: password gate, WebSocket live replies, clickable bot
  buttons, `/start` auto-select, chat cleared on refresh.
- Zero monthly cost, staying inside Oracle's Always Free limits.
- All secrets stay off GitHub: the Telegram session and site password live only in
  the owner's local `.env` and on the VM.
- Keep the local PC setup working for development; this change adds a hosted copy.

## Non-goals

- Changing any app feature, the target bot, or Telegram relay behaviour.
- Multiple users, sign-ups, per-visitor Telegram accounts, or a purchased domain.
- Sending media/files (still placeholders) or keeping chat history on the server.
- High availability, automated upgrades, backups, or a monitoring stack.
- Any tunnel running from the PC — explicitly rejected.

## Anti-goals

- An unauthenticated public site, or a leaked `TG_SESSION` / `SITE_PASSWORD` in git.
- Upgrading the Oracle account to a paid tier or exceeding Always Free limits.
- Making the site look "live" while depending on the owner's PC being awake.

## Constraints

- Oracle asks for a card for identity verification; nothing is charged while the
  account stays in Always Free. The owner must create the account — I cannot.
- Ampere (ARM) capacity varies by Oracle region; the first choice region may be full.
- Telegram may challenge a user session that moves to a datacenter IP, requiring one
  interactive re-login.
- Cloudflare quick tunnels are unusable on this network (QUIC/precheck failures and
  NXDOMAIN), so the VM will use direct inbound access, not a tunnel.
- `TG_SESSION` in the current `.env` is live and must never be pasted into a repo
  file, commit, or chat message in plaintext beyond the owner's own handling.
- `.gitignore` already ignores `.env` (it also has an unrelated uncommitted edit that
  must be left alone).

## Approaches considered

1. **Oracle Always Free VM (chosen).** Free forever, 24/7, full control, and the repo
   already has a Docker deploy note. Cost: account creation with card verification,
   some one-time setup, and a small session-migration risk.
2. **Free PaaS (Render/Koyeb/Fly).** Deploys from GitHub with less server setup, but
   free tiers sleep when idle or require a card, so they are not truly 24/7.
3. **Cheap paid VPS (Hetzner ~$4/mo).** Simplest and very reliable, but costs money.
4. **Keep the PC plus a tunnel.** Rejected by the owner; tunnels here are also broken
   and still die when the PC sleeps.

## How it will be built (decisions made here)

- **Compute:** Oracle Always Free Ampere A1 VM, Ubuntu 24.04 LTS, 1 OCPU / 6 GB — far
  more than this app needs. Region: `ap-mumbai-1` first, fallback `ap-singapore-1`
  if Ampere capacity is unavailable. Owner creates the VM.
- **Static address:** reserve one of Oracle's free static public IPs and attach it to
  the VM, so DNS never needs updating.
- **Network:** Oracle VCN security list and VM `ufw` allow inbound TCP 80 and 443 from
  anywhere. Nothing else is exposed; app port 8000 stays container-internal.
- **Hostname + TLS (my call):** a free DuckDNS subdomain pointing at the reserved IP,
  with Caddy as a reverse proxy providing automatic HTTPS. HTTPS matters because the
  site password crosses the internet. DuckDNS is a stable free DNS name, not a
  tunnel. If the owner declines a DuckDNS account, the fallback is bare `http://IP`
  with no padlock.
- **Deployment (my call):** add a `docker-compose.yml` to the repo with two services:
  `app` (built from the existing `Dockerfile`, `env_file: .env`, internal only,
  `restart: unless-stopped`) and `caddy` (ports 80/443, `restart: unless-stopped`,
  `DOMAIN` env var, `Caddyfile` with `reverse_proxy app:8000`). Update `DEPLOY.md`
  with the exact VM commands. The existing `Dockerfile` stays as-is; it works on ARM.
- **Secrets:** copy the local `.env` to the VM with `scp` — never through git. Keep
  `.env` gitignored. The local copy remains for development.
- **Session migration:** put the existing `TG_SESSION` into the VM `.env` first. If
  Telegram invalidates it from the datacenter IP, run the existing `app.login`
  interactively inside the container on the VM, paste the new session into the VM
  `.env`, and restart. Document both paths in `DEPLOY.md`.
- **Local `.env` is the source of truth (verified during review):** all six required
  keys are present and non-empty, so it can be copied as-is; no hosting-specific
  value changes are planned.
- **Interactive re-login belongs to the owner (my call):** `app.login` needs the
  phone code / 2FA, which only they can supply. The deploy plan includes an explicit
  stop-and-wait step with me driving the command over SSH and the owner supplying the
  code, so the rollout never stalls without an agreed owner.
- **Reliability:** `restart: unless-stopped` on both containers; the cloud VM is
  always on. No auto-update, so a restart never silently pulls a broken image.
- **Verification:** `curl https://DOMAIN/health` returns `{"ok":true}`; the browser
  shows the login page with no warning; entering the password shows "connected";
  sending a test message appears in the Telegram chat with the bot. Only then report
  the final URL to the owner.

## Owner-provided (cannot be delegated)

- Create the Oracle Always Free account and the Ubuntu 24.04 Ampere VM (not created
  yet). The plan starts with this as a prerequisite step.
- Pick the DuckDNS subdomain name and create the free DuckDNS account, pointing it at
  the VM's reserved IP. If they decline, the explicit fallback is bare
  `http://<reserved-ip>` with no TLS and only port 80 open.
- Decide whether to give me the VM public IP and an SSH key/path so I can run the
  deploy and verification directly. If not, the deliverable is a copy-paste runbook
  for the owner and "done" ends at handed-off instructions, not a verified live site.

## Left to the builder

Repo edits, exact commands, commit/push, remote setup, TLS details, and verification.
These are implementation choices, not product decisions.
