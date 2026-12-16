# Permanent Oracle Always Free hosting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the existing password-protected Telegram relay off the Windows PC onto a permanently-on Oracle Always Free VM with a stable HTTPS URL and no tunnel.

**Architecture:** The existing FastAPI app keeps running in its current Docker image, now as one service in a two-service Compose stack. Caddy terminates TLS on 80/443 for a free DuckDNS hostname and reverse-proxies to the app on container-internal port 8000; `restart: unless-stopped` keeps both up. Secrets move from the PC to the VM by `scp` only — never through git.

**Tech Stack:** Docker Compose, Caddy 2 (alpine), Oracle Cloud Always Free Ampere A1 + Ubuntu 24.04, DuckDNS, PowerShell/SSH from Windows, pytest for config tests.

**Spec:** `docs/superpowers/specs/2026-12-16-permanent-oracle-hosting-design.md`

## Global Constraints

- VM: Oracle Always Free Ampere A1, Ubuntu 24.04 LTS, 1 OCPU / 6 GB; region `ap-mumbai-1`, fallback `ap-singapore-1`.
- Reserve one of Oracle's free static public IPs and attach it to the VM.
- Inbound TCP 80 and 443 only; app port 8000 must stay container-internal (never published).
- Hostname: `information-relay-viren.duckdns.org` (owner may rename); DNS A record → reserved IP.
- Both Compose services use `restart: unless-stopped`. No auto-update.
- `.env` stays gitignored; local `.env` is the copy source. Never paste secret values into a repo file or commit.
- No tunnel runs from the PC. Cloudflare quick tunnels are broken on this network.
- Verification gate: `https://<DOMAIN>/health` returns `{"ok":true}`, login works, and a test message appears in the Telegram chat with `@GrpAnOnYmOusOsInT_bot`.
- If Telegram challenges the moved session, the interactive `app.login` must be driven with the owner supplying phone code / 2FA.

## Review Focus

These are the likely failures the config tests cannot prove; each is pinned to a step in Task 3.

- SSH from Windows fails on key path or host-key prompt, so no deploy happens → Task 3 Step 1 preflight must print `READY`.
- Telegram invalidates `TG_SESSION` from the datacenter IP, so the site looks healthy but relays nothing → Task 3 Step 7 must see the sent message in Telegram and a bot reply in the web chat.
- DuckDNS or Caddy TLS is misconfigured, so the link shows a cert error or warning page → Task 3 Step 6 must get `{"ok":true}` over HTTPS with a browser padlock.
- Containers do not come back after a VM reboot, so "permanent" silently fails → Task 3 Step 8 must re-check `/health` after `sudo reboot`.
- Mumbai has no Ampere capacity, so the VM cannot be created → Task 3 Step 1 must switch the region to Singapore before proceeding.

---

### Task 1: Container topology for permanent hosting

**Files:**
- Create: `docker-compose.yml`
- Create: `Caddyfile`
- Modify: `.env.example` (add `DOMAIN=`)
- Test: `tests/test_deploy_config.py`

**Interfaces:**
- Consumes: `Dockerfile` — builds an image exposing 8000 with `CMD` honoring `PORT` (default 8000).
- Produces: Compose services `app` (internal 8000, `env_file: .env`) and `caddy` (80/443, `DOMAIN` env var, `Caddyfile` mounted, named volumes `caddy_data` and `caddy_config`); Caddyfile route `{$DOMAIN}` → `reverse_proxy app:8000`; test module used by Task 2.

- [ ] **Step 1: Write the failing topology tests**

Create `tests/test_deploy_config.py` with these tests, reading files relative to the repo root:
- `test_compose_exposes_only_80_and_443`: `'80:80' in text`, `'443:443' in text`, `'8000:8000' not in text`.
- `test_both_services_restart_unless_stopped`: `text.count('restart: unless-stopped') == 2`.
- `test_app_service_uses_env_file_and_internal_port`: `'env_file: .env' in text` and `'expose:' in text` and `'- "8000"' in text`.
- `test_caddyfile_reverses_to_app`: `'{$DOMAIN}' in caddy` and `'reverse_proxy app:8000' in caddy`.
- `test_env_example_documents_domain` and `test_gitignore_ignores_env`: `'DOMAIN=' in env_example` and `'.env' in gitignore.splitlines()`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_deploy_config.py -v`
Expected: FAIL on missing `docker-compose.yml` / `Caddyfile` / tests module.

- [ ] **Step 3: Create the topology files**

Write `docker-compose.yml` with exactly: service `app` (`build: .`, `restart: unless-stopped`, `env_file: .env`, block-style `expose` with one item `- "8000"`); service `caddy` (`image: caddy:2-alpine`, `restart: unless-stopped`, block-style `ports` with items `- "80:80"` and `- "443:443"`, `environment` containing `- DOMAIN=${DOMAIN}`, `volumes` mounting `./Caddyfile:/etc/caddy/Caddyfile:ro`, `caddy_data:/data`, `caddy_config:/config`, block-style `depends_on` with `- app`); top-level `volumes` with `caddy_data` and `caddy_config`.

Write `Caddyfile` containing only:

```
{$DOMAIN} {
    reverse_proxy app:8000
}
```

Add a blank `DOMAIN=` line to `.env.example`. Leave `.gitignore` and `Dockerfile` untouched.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_deploy_config.py -v`
Expected: 6 PASS.

- [ ] **Step 5: Commit**

```bash
git add docker-compose.yml Caddyfile .env.example tests/test_deploy_config.py
git commit -m "feat: add Compose + Caddy topology for permanent hosting"
```

---

### Task 2: Operator runbook and local docs

**Files:**
- Modify: `DEPLOY.md`
- Modify: `README.md`
- Modify: `tests/test_deploy_config.py`

**Interfaces:**
- Consumes: Task 1's `docker-compose.yml`, `Caddyfile`, `.env.example`.
- Produces: `DEPLOY.md` as the ordered operator runbook used by Task 3; README updated so local dev instructions remain valid.

- [ ] **Step 1: Write the failing runbook tests**

Append to `tests/test_deploy_config.py` a test `test_deploy_runbook_covers_oracle_flow` that reads `DEPLOY.md` and asserts each literal is present: `ap-mumbai-1`, `ap-singapore-1`, `24.04`, `Ampere`, `ufw allow`, `scp .env`, `docker compose up -d`, `DuckDNS`, `app.login`, `/health`, `reboot`. Append `test_readme_mentions_permanent_host` asserting `DEPLOY.md` appears in `README.md`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_deploy_config.py -v`
Expected: FAIL on the two new tests.

- [ ] **Step 3: Write the runbook**

Replace `DEPLOY.md` with an ordered runbook covering, in this order: Oracle Always Free signup (owner only; card identity check, no charge), VM creation (Ubuntu 24.04 Ampere, 1 OCPU/6 GB, `ap-mumbai-1`, fallback `ap-singapore-1`), reserve and attach the free static IP, VCN ingress rules for TCP 80/443, install Docker (`apt install docker.io git`, `systemctl enable --now docker`), clone `https://github.com/virensheoran/information-relay.git`, `scp .env` from the PC, add `DOMAIN=` to the VM `.env`, point the DuckDNS A record at the reserved IP, VM `ufw allow 80/tcp` and `443/tcp`, `docker compose up -d --build`, verify `curl https://<DOMAIN>/health`, browser login and test message, the interactive `app.login` recovery path (owner supplies code/2FA, then `docker compose restart app`), and a post-reboot check. Keep the warning that anyone with the password can send as the owner's Telegram account.

In `README.md`, change the intro so it describes the local PC as development and points to `DEPLOY.md` for the permanent 24/7 hosted copy; keep the local run and test sections intact.

- [ ] **Step 4: Run the full test suite to verify nothing regressed**

Run: `.\.venv\Scripts\python.exe -m pytest -q`
Expected: all tests PASS (existing suite plus `test_deploy_config.py`).

- [ ] **Step 5: Commit**

```bash
git add DEPLOY.md README.md tests/test_deploy_config.py
git commit -m "docs: full Oracle permanent-hosting runbook"
git push origin master
```

---

### Task 3: Deploy and verify on the live VM

**Files:** none in the repo (remote VM state only).

**Interfaces:**
- Consumes: pushed commit from Task 2, local `.env`, owner-provided VM IP and SSH key.
- Produces: a live HTTPS URL reported to the owner, verified end to end.

- [ ] **Step 1: Create the VM and prove SSH works**

Owner creates the VM per `DEPLOY.md`; if `ap-mumbai-1` has no Ampere capacity, switch to `ap-singapore-1` (Review Focus: capacity). Generate an SSH key on the PC if needed and have the owner add its public key to the VM. Run:

```powershell
ssh -i <key-path> -o StrictHostKeyChecking=accept-new ubuntu@<VM-IP> "echo READY"
```

Expected: `READY`. Do not proceed without it.

- [ ] **Step 2: Prepare the VM**

SSH in and run: `sudo apt update && sudo apt install -y docker.io git`, `sudo systemctl enable --now docker`, `git clone https://github.com/virensheoran/information-relay.git ~/information-relay`. Verify `docker --version` and `uname -m` (must be `aarch64`). Confirm `git -C ~/information-relay rev-parse --short HEAD` matches the pushed local commit.

- [ ] **Step 3: Transfer secrets without git**

From the PC run `scp -i <key-path> .env ubuntu@<VM-IP>:~/information-relay/.env`, then on the VM append `DOMAIN=information-relay-viren.duckdns.org` to that `.env` if absent. Verify over SSH: `grep -c '^TG_SESSION=' ~/information-relay/.env` prints `1`, and `git -C ~/information-relay ls-files .env` prints nothing. Never print secret values.

- [ ] **Step 4: Open networking and DNS**

Owner points the DuckDNS A record at the reserved IP. Confirm from the PC with `Resolve-DnsName information-relay-viren.duckdns.org` that the address equals the reserved IP. On the VM add the VCN-side ingress rules (80/443 from `0.0.0.0/0`) if not already set, then `sudo ufw allow 80/tcp`, `sudo ufw allow 443/tcp`. Confirm from the PC that `Test-NetConnection -ComputerName <VM-IP> -Port 443` reports `TcpTestSucceeded : True`.

- [ ] **Step 5: Start the stack**

On the VM run `cd ~/information-relay && docker compose up -d --build`. Confirm `docker compose ps` shows both `app` and `caddy` as `Up`, and `curl -fsS -k https://<VM-IP>/health` reaches the app.

- [ ] **Step 6: Verify HTTPS (Review Focus: TLS/DNS)**

From the PC run `curl -fsS https://information-relay-viren.duckdns.org/health`.
Expected: `{"ok":true}`. Open the same URL in a browser and confirm the padlock and no warning page.

- [ ] **Step 7: Verify the relay end to end (Review Focus: session challenge)**

In the browser, enter the site password, confirm the banner says `connected`, and send `PERMANENT SITE TEST <timestamp>`. Confirm the message appears in Telegram with `@GrpAnOnYmOusOsInT_bot` and that a bot reply appears in the web chat. If the session was invalidated, stop and wait for the owner: they supply the phone code / 2FA while `docker compose run --rm app python -m app.login` runs interactively on the VM, then put the new `TG_SESSION` into the VM `.env` and `docker compose restart app`; repeat this step.

- [ ] **Step 8: Verify reboot resilience (Review Focus: restart)**

On the VM run `sudo reboot`, wait for it to return, then run `docker compose ps` in `~/information-relay` (both `Up`) and from the PC `curl -fsS https://information-relay-viren.duckdns.org/health` → `{"ok":true}`.

- [ ] **Step 9: Hand over**

Report the final URL, confirm the password is unchanged, and note that the site now runs independently of the PC. No repo commit is needed for this task.
