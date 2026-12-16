# Permanent no-card hosting on Render

## Intent and why

The owner has no card and no PC-based setup they are willing to rely on, but still wants
one permanent public link for the password-protected Information chat relay. Every
temporary tunnel has expired or changed address; the final link must not do either.

## Goals

- One stable public HTTPS URL that works from a phone browser with no app installation,
  no phone number, and no warning page.
- Zero money and no card, including no identity-verification card.
- Nothing depends on the owner's PC being on.
- Preserve the password gate, WebSocket live replies, bot buttons, `/start` handling,
  and chat reset on refresh.
- Keep `SITE_PASSWORD`, `TG_SESSION`, and all other secrets out of the repository.

## Non-goals

- Oracle Always Free hosting (blocked: needs a card).
- A guaranteed uptime SLA or paid support.
- Changing the site password or the Telegram bot handle.

## Anti-goals

- Another expiring tunnel URL or a URL that changes on restart.
- A setup that only works while a Windows PC stays awake.
- Committing secret values, even temporarily.

## Constraints

- Render free web services are free with no payment method, support WebSockets and
  managed HTTPS, and have a permanent `onrender.com` hostname.
- Render free services spin down after 15 minutes without inbound traffic; the next
  request takes about a minute and shows a loading page.
- Render grants 750 free instance-hours per workspace per calendar month; 24/7 running
  uses about 720 hours, so a continuous keep-alive fits.
- Render free services have no shell and an ephemeral filesystem; secrets must live in
  Render environment variables, not in files.
- GitHub Actions `schedule` events have a 5-minute minimum and are free for public
  repos; GitHub disables scheduled workflows after 60 days of repo inactivity.
- A datacenter IP may cause Telegram to challenge the saved session; recovery requires
  a one-time local login and a pasted replacement session value.

## Approaches

1. **Render free web service + GitHub Actions keep-alive (chosen).** No card, no PC,
   permanent URL; a 5-minute `/health` ping keeps the free instance warm. Trade-off:
   a delayed ping causes a roughly one-minute wake-up and any bot replies in that
   minute are missed; a commit is needed at least every 60 days so GitHub keeps the
   scheduled workflow enabled.
2. **Oracle Cloud Always Free VM.** True 24/7 with no sleep, but signup requires a card
   for identity verification, which the owner does not have.
3. **Home PC with DuckDNS and port forwarding.** Permanent URL and no card, but only
   online while the PC stays on; the owner rejected PC-dependent hosting.
4. **Hugging Face Spaces / Koyeb.** Compute Spaces and always-on Koyeb services now
   require a paid plan, so they fail the no-card constraint.

## Decisions (builder's calls)

- Render service name `information-relay`, giving `https://information-relay.onrender.com`.
  If that name is taken at deploy time, use the URL Render assigns and update the
  keep-alive workflow and runbook to match before finishing.
- Deploy from the existing public GitHub repo with the existing Dockerfile; no app code
  changes are needed because `CMD` already reads `PORT` and binds `0.0.0.0`.
- Keep the Oracle/Compose files in the repo as an unused fallback; make `DEPLOY.md`
  describe only the Render route.
- Keep the keep-alive in this repo (`.github/workflows/keep-alive.yml`) so no second
  account is required.
- If Telegram challenges the session, re-run `python -m app.login` locally and paste
  the new value into Render's `TG_SESSION` variable; do not add a web login flow.

## What is left to the builder

The implementation plan supplies the exact workflow file, tests, runbook, and live
verification steps.
