from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8-sig")


def test_compose_exposes_only_80_and_443():
    text = _read("docker-compose.yml")
    assert "80:80" in text
    assert "443:443" in text
    assert "8000:8000" not in text


def test_both_services_restart_unless_stopped():
    text = _read("docker-compose.yml")
    assert text.count("restart: unless-stopped") == 2


def test_app_service_uses_env_file_and_internal_port():
    text = _read("docker-compose.yml")
    assert "env_file: .env" in text
    assert "expose:" in text
    assert '- "8000"' in text


def test_caddyfile_reverses_to_app():
    text = _read("Caddyfile")
    assert "{$DOMAIN}" in text
    assert "reverse_proxy app:8000" in text


def test_env_example_documents_domain():
    assert "DOMAIN=" in _read(".env.example")


def test_gitignore_ignores_env():
    assert ".env" in _read(".gitignore").splitlines()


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


def test_readme_mentions_render_host():
    text = _read("README.md")
    assert "Render" in text
    assert "DEPLOY.md" in text


def test_keep_alive_workflow_pings_permanent_url():
    text = _read(".github/workflows/keep-alive.yml")
    assert "schedule:" in text
    assert 'cron: "*/5 * * * *"' in text
    assert "curl -fsS https://information-relay.onrender.com/health" in text
    assert "workflow_dispatch:" in text
