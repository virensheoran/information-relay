# Permanent No-Card Hosting on Render Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put the Information chat relay on one permanent, free, no-card public HTTPS URL that stays live without the owner's PC.

**Architecture:** Deploy the existing GitHub repo's Dockerfile to a Render free Web Service with secrets in Render environment variables. A GitHub Actions workflow pings `/health` every 5 minutes so the free instance does not idle out. The existing app, password, bot handle, and Telegram session are unchanged.

**Tech Stack:** Render free Web Service (Docker), GitHub Actions, existing FastAPI/Telethon app, curl.

**Spec:** `docs/superpowers/specs/2026-12-16-render-free-hosting-design.md`

## Global Constraints

- Public URL must be `https://information-relay.onrender.com` unless that name is taken, in which case Render's assigned URL is used and the workflow and runbook are updated to match.
- No card, no payment method, no paid plan, and no PC dependency.
- The site password stays `Info-9f3Kq7Wz2Lm8pR4t`; the bot stays `@GrpAnOnYmOusOsInT_bot`.
- Never commit `.env` or any secret value; the six required settings are `BOT_USERNAME`, `SITE_PASSWORD`, `TG_SESSION`, `TG_API_ID`, `TG_API_HASH`, `SECRET_KEY`.
- Render free instance cap: 750 hours per calendar month; idle spin-down after 15 minutes; spin-up takes about one minute.
- Keep-alive interval: 5 minutes (`*/5 * * * *`), the minimum GitHub schedule interval.
- GitHub disables scheduled workflows after 60 days with no repository commits.

## Review Focus

- Cold start after idle: a visitor can hit Render's loading page and wait about one minute; Task 3 checks `/health` after 20 minutes to prove the keep-alive prevents it.
- Monthly hour cap: a warm service can exceed the 750 free hours; Task 3 checks Render's usage page stays under the cap.
- Disabled schedule: 60 days without commits stops the pings; Task 2 pins a runbook test containing `60 days` and the recovery step.
- Telegram session challenge: a datacenter IP can invalidate `TG_SESSION`; Task 2 pins an `app.login` recovery test and Task 3 checks the site banner says `connected`.
- Secret leakage: a value from `.env` can end up tracked; Task 2 pins a runbook test containing `never commit` and Task 3 checks `git status --short` is clean before pushing.

---

### Task 1: GitHub Actions keep-alive workflow

**Files:**
- Create: `.github/workflows/keep-alive.yml`
- Test: `tests/test_deploy_config.py`

**Interfaces:**
- Consumes: existing `tests/test_deploy_config.py` helper `_read(name)` relative to repo root.
- Produces: a scheduled workflow whose only job runs `curl -fsS https://information-relay.onrender.com/health`; the live URL is consumed by Task 3.

- [ ] **Step 1: Write the failing workflow test**

Append to `tests/test_deploy_config.py`:

```python
def test_keep_alive_workflow_pings_permanent_url():
    text = _read(".github/workflows/keep-alive.yml")
    assert "schedule:" in text
    assert 'cron: "*/5 * * * *"' in text
    assert "curl -fsS https://information-relay.onrender.com/health" in text
    assert "workflow_dispatch:" in text
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_deploy_config.py::test_keep_alive_workflow_pings_permanent_url -v`
Expected: FAIL because `.github/workflows/keep-alive.yml` does not exist.

- [ ] **Step 3: Create the workflow**

Create `.github/workflows/keep-alive.yml` with:

```yaml
name: Keep permanent site awake

on:
  schedule:
    - cron: "*/5 * * * *"
  workflow_dispatch:

jobs:
  ping:
    runs-on: ubuntu-latest
    steps:
      - name: Ping health endpoint
        run: curl -fsS https://information-relay.onrender.com/health
```

Do not add secrets or a checkout step; the job only needs `curl`.

- [ ] **Step 4: Run the test to verify it passes**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_deploy_config.py -v`
Expected: all tests PASS, including the new one.

- [ ] **Step 5: Run the full suite and commit**

Run: `.\.venv\Scripts\python.exe -m pytest -q`
Expected: 35 passed, 1 warning.

```bash
git add .github/workflows/keep-alive.yml tests/test_deploy_config.py
git commit -m "ci: keep Render free service awake with 5-minute health ping"
```

### Task 2: Render runbook and local docs

**Files:**
- Modify: `DEPLOY.md`
- Modify: `README.md`
- Modify: `tests/test_deploy_config.py`

**Interfaces:**
- Consumes: Task 1's `.github/workflows/keep-alive.yml`.
- Produces: `DEPLOY.md` as the exact Render click-through and recovery guide used by Task 3; README points to it.

- [ ] **Step 1: Replace the Oracle runbook test with the Render runbook test**

In `tests/test_deploy_config.py`, delete `test_deploy_runbook_covers_oracle_flow` and append:

```python
def test_deploy_runbook_covers_render_flow():
    text = _read("DEPLOY.md")
    for literal in (
        "render.com",
        "information-relay.onrender.com",
        "Sign in with GitHub",
        "Free",
        "BOT_USERNAME",
        "SITE_PASSWORD",
        "TG_SESSION",
        "TG_API_ID",
        "TG_API_HASH",
        "SECRET_KEY",
        ".github/workflows/keep-alive.yml",
        "60 days",
        "never commit",
        "/health",
        "connected",
        "app.login",
    ):
        assert literal in text
```

Replace `test_readme_mentions_permanent_host` with:

```python
def test_readme_mentions_render_host():
    text = _read("README.md")
    assert "Render" in text
    assert "DEPLOY.md" in text
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_deploy_config.py -v`
Expected: FAIL on both new tests because the docs still describe Oracle.

- [ ] **Step 3: Rewrite `DEPLOY.md`**

Replace its whole content with a Render runbook containing, in this order:

1. Title `# Permanent hosting on Render (no card, no PC)` and a short note that Oracle is the fallback but needs a card.
2. `Before you start`: a free Render account created with **Sign in with GitHub**, the existing public repo, and the local `.env`; state **never commit** secrets.
3. `Create the service`: Dashboard → New → Web Service → select `virensheoran/information-relay` → name `information-relay` → runtime Docker from the existing Dockerfile → branch `master` → plan **Free**.
4. `Add environment variables`: exactly `BOT_USERNAME`, `SITE_PASSWORD`, `TG_SESSION`, `TG_API_ID`, `TG_API_HASH`, `SECRET_KEY`, copied from `.env` into Render's private env vars, never into files.
5. `Deploy`: click Create Web Service, wait for status Live, note the permanent URL `https://information-relay.onrender.com`.
6. `Verify`: `curl -fsS https://information-relay.onrender.com/health` must print `{"ok":true}`; browser must show the padlock and login screen with no warning page.
7. `Verify the relay`: enter `SITE_PASSWORD`, banner must say `connected`, send a test message, confirm it in Telegram and the bot reply in the web chat.
8. `Keep it awake`: describe `.github/workflows/keep-alive.yml`, the `*/5 * * * *` ping to `/health`, the 750 free hours per month, and that a commit is needed at least every `60 days` so GitHub does not disable the schedule; explain the about-one-minute wake-up if a ping is late.
9. `If Telegram logs the session out`: run `python -m app.login` locally, paste the new value into Render's `TG_SESSION` variable, redeploy, recheck the relay.
10. `Security warning`: the password grants send access; do not share it or the session.

- [ ] **Step 4: Update `README.md`**

Replace the paragraph that says the permanent copy runs on Oracle with one saying it runs on Render at `https://information-relay.onrender.com` and that `DEPLOY.md` has the details. Leave the local development steps unchanged.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `.\.venv\Scripts\python.exe -m pytest tests/test_deploy_config.py -v`
Expected: all tests PASS.

Run: `.\.venv\Scripts\python.exe -m pytest -q`
Expected: 35 passed, 1 warning.

- [ ] **Step 6: Commit and push**

```bash
git add DEPLOY.md README.md tests/test_deploy_config.py
git commit -m "docs: replace Oracle runbook with no-card Render hosting"
git push origin master
```

Confirm `git status --short` shows no untracked or modified secret files other than the pre-existing `.gitignore` change.

### Task 3: Deploy live and verify the permanent URL

**Files:** none (Render dashboard, GitHub, local `.env` for reference).

**Interfaces:**
- Consumes: Task 1's workflow, Task 2's runbook, and the local `.env` that already holds the six required settings.
- Produces: the live permanent URL and a verified end-to-end relay.

- [ ] **Step 1: Sign in to Render with GitHub**

Open `https://dashboard.render.com/register`, choose **Sign in with GitHub**, and authorize. No card field is required. If a handoff is needed for the GitHub authorization, hand off to the owner rather than entering credentials.

- [ ] **Step 2: Create the Web Service**

Dashboard → New → Web Service → select `virensheoran/information-relay` → name `information-relay` → runtime Docker → branch `master` → plan **Free**. Record the assigned URL; if it is not `https://information-relay.onrender.com`, edit the keep-alive workflow and `DEPLOY.md` to the assigned URL, commit, and push before continuing.

- [ ] **Step 3: Add the six environment variables**

Add `BOT_USERNAME`, `SITE_PASSWORD`, `TG_SESSION`, `TG_API_ID`, `TG_API_HASH`, `SECRET_KEY` from the local `.env` into Render's private environment variables. Do not print their values or write them into any tracked file.

- [ ] **Step 4: Wait for deployment**

Click Create Web Service and wait until the service status is **Live** and the deploy log shows the container started on Render's `PORT`.

- [ ] **Step 5: Verify HTTPS health**

Run: `curl -fsS https://information-relay.onrender.com/health`
Expected output: `{"ok":true}`. Confirm the browser shows the padlock and the login screen with no warning page.

- [ ] **Step 6: Verify the relay end to end**

Open the URL in a phone-sized browser, enter `SITE_PASSWORD`, confirm the banner says `connected`, send a test message, confirm it appears in Telegram with `@GrpAnOnYmOusOsInT_bot`, and confirm the bot's reply appears in the web chat.

- [ ] **Step 7: Verify the keep-alive**

Check GitHub → Actions → `Keep permanent site awake` shows a successful run. Wait 20 minutes, then run `curl -fsS -w "\n%{time_total}\n" https://information-relay.onrender.com/health`; expected `{"ok":true}` with a fast response and no Render loading page.

- [ ] **Step 8: Check the free-hour budget**

In Render's dashboard usage page, confirm monthly instance hours are below 750. Note in the final report that a commit every 60 days keeps GitHub's scheduled workflow enabled.

- [ ] **Step 9: Report the result**

Give the owner the final URL, confirm the password is unchanged, and state the two caveats: a late ping causes a roughly one-minute wake-up, and a Telegram session challenge needs a one-time local `python -m app.login` plus a new `TG_SESSION` value in Render.
