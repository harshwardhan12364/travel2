from pathlib import Path

from app.core.config import BACKEND_ENV_FILE, Settings


def test_backend_configuration_uses_backend_env_file(monkeypatch):
    backend_dir = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(backend_dir)

    assert BACKEND_ENV_FILE == backend_dir / ".env"
    assert BACKEND_ENV_FILE.is_absolute()
    assert Settings.model_config["env_file"] == BACKEND_ENV_FILE
    Settings()
