import os
import yaml
from pydantic_settings import BaseSettings
from pydantic import SecretStr, Field
from tzlocal import get_localzone_name

class Settings(BaseSettings):
    # Core paths - no hardcoded values
    argus_root: str = Field(default="")
    project_root: str = Field(default_factory=lambda: os.getcwd())

    # Storage configuration
    storage_hdf5_subdir: str = Field(default="data/grids/hdf5")
    storage_webp_subdir: str = Field(default="data/grids/webp")

    # Time and scheduling
    preferred_timezone: str = Field(default_factory=get_localzone_name)
    interval_seconds: int = Field(default=60)
    max_runtime_hours: int = Field(default=0)

    # Data collection settings
    vital_skip_enabled: bool = Field(default=True)
    max_failure_threshold_percent: float = Field(default=10.0)

    # API connections
    api_connections: dict = Field(default_factory=dict)

    # Semantic map
    semantic_map_path: str = Field(default="semantic_map.yaml")

    @property
    def hdf5_dir(self) -> str:
        """Get the full HDF5 storage directory path"""
        return os.path.join(self.argus_root, self.storage_hdf5_subdir)

    @property
    def webp_dir(self) -> str:
        """Get the full WebP storage directory path"""
        return os.path.join(self.argus_root, self.storage_webp_subdir)

    @property
    def semantic_map_full_path(self) -> str:
        """Get the full path to the semantic map file"""
        return os.path.join(self.project_root, self.semantic_map_path)

def get_global_config_path() -> str:
    return os.path.join(os.getcwd(), "argus_config.yaml")

def load_settings() -> Settings:
    """Load settings from YAML config file with environment variable overrides"""
    config_path = get_global_config_path()
    config_data = {}

    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            loaded_data = yaml.safe_load(f)
            if loaded_data is not None:
                config_data = loaded_data

    # Ensure required fields have proper defaults
    if 'api_connections' not in config_data:
        config_data['api_connections'] = {}

    # Create settings instance with config file data
    settings = Settings(**config_data)
    return settings

def load_config() -> dict:
    """Legacy function for backward compatibility - returns dict"""
    settings = load_settings()
    return settings.model_dump()

def save_config(config_data: dict):
    """Save configuration to YAML file"""
    config_path = get_global_config_path()
    with open(config_path, "w") as f:
        yaml.safe_dump(config_data, f, default_flow_style=False)
