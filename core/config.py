import os
from pathlib import Path
from dataclasses import dataclass

@dataclass
class AppConfig:
    APP_NAME: str = "GitSphere"
    APP_DIR: Path = Path(os.path.expanduser("~")) / ".gitsphere"
    DB_PATH: Path = APP_DIR / "gitsphere.db"
    PLUGINS_DIR: Path = APP_DIR / "plugins"
    LOGS_DIR: Path = APP_DIR / "logs"
    
    # Defaults
    DEFAULT_THEME: str = "dark"
    DEFAULT_FONT_FAMILY: str = "Segoe UI"
    DEFAULT_FONT_SIZE: int = 10
    DEFAULT_BRANCH: str = "main"

# Global Config Instance
config = AppConfig()

def ensure_app_directories():
    """Ensure that the local App directory structure exists."""
    config.APP_DIR.mkdir(parents=True, exist_ok=True)
    config.PLUGINS_DIR.mkdir(parents=True, exist_ok=True)
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)

ensure_app_directories()
