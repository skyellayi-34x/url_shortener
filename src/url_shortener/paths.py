import os
from pathlib import Path


def project_root() -> Path:
    return Path(os.getenv("URL_SHORTENER_ROOT", Path.cwd()))


def database_dir() -> Path:
    return Path(os.getenv("URL_SHORTENER_DATABASE_DIR", project_root() / "database"))


def cache_dir() -> Path:
    return Path(os.getenv("URL_SHORTENER_CACHE_DIR", project_root() / "cache"))
