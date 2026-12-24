"""Application configuration, read from environment variables (prefix LPR_).

On an installed server these live in /etc/lpr-importer/lpr-importer.env.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LPR_", env_file=None)

    database_url: str = "postgresql+psycopg://lprimporter@/lprimporter"
    secret_key: str = "change-me"
    # Public URL of the app, used for SSO redirects and links in mail.
    base_url: str = "http://localhost:8080"
    cookie_secure: bool = False

    repo_dir: Path = REPO_ROOT
    state_dir: Path = Path("/var/lib/lpr-importer")
    # Written by the root-run updater (root-owned); older installs used state_dir.
    update_log_dir: Path = Path("/var/log/lpr-importer")
    frontend_dist: Path = REPO_ROOT / "frontend" / "dist"
    # Command that starts the privileged update unit; overridable for tests.
    update_command: str = "sudo -n /usr/bin/systemctl start --no-block lpr-importer-update.service"
    # Fake UniFi Access consoles for development and demos: "" (off), "empty" or "demo".
    access_mock: str = ""
    # Run background jobs in the request instead of a thread (tests).
    jobs_inline: bool = False
    # Run scheduled backups in the background (off in tests).
    scheduler: bool = True

    @property
    def secret_key_ok(self) -> bool:
        """The secret key encrypts stored passwords and tokens: it must be long and not the example value."""
        return self.secret_key != "change-me" and len(self.secret_key) >= 32


@lru_cache
def get_settings() -> Settings:
    return Settings()
