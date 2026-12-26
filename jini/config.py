"""Settings from environment variables, with optional .env and targets.json files."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_APPS = {"notepad": "notepad.exe", "calculator": "calc.exe", "paint": "mspaint.exe"}
DEFAULT_SITES = {
    "youtube": "https://www.youtube.com/",
    "github": "https://github.com/",
    "chatgpt": "https://chatgpt.com/",
    "gmail": "https://mail.google.com/",
    "whatsapp": "whatsapp://",
}


def load_env_file(path: Path) -> None:
    """Read KEY=value lines. Real environment variables take priority."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    api_key: str = ""
    model: str = "gemini-3.5-flash-lite"
    db_path: str = "jini.db"
    country_code: str = "+91"
    apps: dict = field(default_factory=lambda: dict(DEFAULT_APPS))
    sites: dict = field(default_factory=lambda: dict(DEFAULT_SITES))


def load_settings(root: Path | None = None) -> Settings:
    root = root or Path.cwd()
    load_env_file(root / ".env")
    apps, sites = dict(DEFAULT_APPS), dict(DEFAULT_SITES)
    targets = root / "targets.json"
    if targets.exists():
        data = json.loads(targets.read_text(encoding="utf-8-sig"))
        apps.update({k.lower(): v for k, v in data.get("apps", {}).items()})
        sites.update({k.lower(): v for k, v in data.get("sites", {}).items()})
    return Settings(
        api_key=os.getenv("GEMINI_API_KEY", ""),
        model=os.getenv("JINI_MODEL", Settings.model),
        db_path=os.getenv("JINI_DB", str(root / "jini.db")),
        country_code=os.getenv("JINI_COUNTRY_CODE", Settings.country_code),
        apps=apps,
        sites=sites,
    )
