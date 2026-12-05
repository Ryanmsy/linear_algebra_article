"""Runtime configuration, read from environment variables (12-factor style).

Nothing environment-specific is hardcoded: local dev uses the defaults, Render
sets ALLOWED_ORIGINS to the Vercel URL.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Comma-separated so it is easy to type in a dashboard: "https://a.app,https://b.app"
    allowed_origins: str = "http://localhost:3000"
    data_dir: Path = DEFAULT_DATA_DIR

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
