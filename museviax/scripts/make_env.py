"""Creates .env from .env.example with a fresh random SECRET_KEY. Never overwrites an existing .env."""
import re
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target, example = root / ".env", root / ".env.example"
if target.exists():
    print(".env already exists - leaving it untouched.")
else:
    text = example.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^SECRET_KEY=.*$", f"SECRET_KEY={secrets.token_urlsafe(48)}", text)
    target.write_text(text, encoding="utf-8")
    print("Created .env with a random SECRET_KEY.")
