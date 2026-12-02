"""Application settings, read from environment variables / the .env file in the project root."""
import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
AI_ENGINE_DIR = ROOT / "ai-engine"
if str(AI_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_DIR))  # makes `import museviax_ai` work


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/museviax"
    secret_key: str = ""
    access_token_expire_minutes: int = 720
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    uploads_dir: str = str(ROOT / "uploads")
    max_upload_mb: int = 8
    ai_detector: str = "auto"  # auto | segformer | none
    seed_sample_data: bool = True

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def products_dir(self) -> Path:
        return Path(self.uploads_dir) / "products"

    @property
    def customer_dir(self) -> Path:
        return Path(self.uploads_dir) / "customer"

    def require_secret(self) -> str:
        if not self.secret_key or self.secret_key.startswith("change-me") or len(self.secret_key) < 24:
            raise RuntimeError(
                "SECRET_KEY is missing or too weak. Copy .env.example to .env and set SECRET_KEY to a long random "
                "value (start.bat does this automatically)."
            )
        return self.secret_key


settings = Settings()
