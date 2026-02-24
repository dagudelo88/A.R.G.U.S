import os
import yaml
from pydantic_settings import BaseSettings
from pydantic import SecretStr, Field
from tzlocal import get_localzone_name

class Settings(BaseSettings):
    argus_root: str = Field(default="")
    timezone: str = Field(default_factory=get_localzone_name)
    api_key: SecretStr = Field(default=SecretStr(""))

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
