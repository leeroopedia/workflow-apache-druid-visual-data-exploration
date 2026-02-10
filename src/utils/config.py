"""Configuration loading and validation.

Loads YAML configuration files and merges them with defaults.
"""

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "default.yaml"


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load configuration from a YAML file.

    If a custom path is given, it is merged on top of the defaults.

    Args:
        config_path: Path to a YAML config file. Defaults to ``config/default.yaml``.

    Returns:
        Configuration dictionary.
    """
    config = _load_yaml(DEFAULT_CONFIG_PATH)

    if config_path and Path(config_path) != DEFAULT_CONFIG_PATH:
        custom = _load_yaml(Path(config_path))
        config = _deep_merge(config, custom)

    logger.debug("Loaded configuration with keys: %s", list(config.keys()))
    return config


def _load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML file and return its contents."""
    if not path.exists():
        logger.warning("Config file not found: %s", path)
        return {}
    with open(path) as f:
        data = yaml.safe_load(f)
    return data if isinstance(data, dict) else {}


def _deep_merge(base: dict, override: dict) -> dict:
    """Deep-merge two dictionaries, with override taking precedence."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result
