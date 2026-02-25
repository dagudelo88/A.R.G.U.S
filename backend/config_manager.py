import os
import yaml
from pydantic_settings import BaseSettings
from pydantic import SecretStr, Field
from tzlocal import get_localzone_name

class Settings(BaseSettings):
    argus_root: str = Field(default="")
    preferred_timezone: str = Field(default_factory=get_localzone_name)
    api_connections: dict = Field(default_factory=dict)
    interval_seconds: int = Field(default=10)
    max_runtime_hours: int = Field(default=0)
    vital_skip_enabled: bool = Field(default=True)

def get_global_config_path() -> str:
    return os.path.join(os.getcwd(), "argus_config.yaml")

def load_config() -> dict:
    config_path = get_global_config_path()
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            return yaml.safe_load(f) or {}
    return {}

def save_config(config_data: dict):
    config_path = get_global_config_path()
    with open(config_path, "w") as f:
        yaml.safe_dump(config_data, f)
