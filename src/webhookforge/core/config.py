"""
Configuration management for WebhookForge.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


DEFAULT_CONFIG = {
    "server": {
        "host": "0.0.0.0",
        "port": 9090,
        "debug": False,
        "workers": 1,
    },
    "storage": {
        "type": "json",  # json or sqlite
        "path": "data/webhooks.json",
        "max_messages": 1000,
        "auto_cleanup": True,
        "cleanup_interval_hours": 24,
        "message_retention_days": 7,
    },
    "security": {
        "secret_header": "X-Webhook-Secret",
        "allowed_ips": [],
        "rate_limit": {
            "enabled": True,
            "max_requests": 100,
            "window_seconds": 60,
        },
        "cors_origins": ["*"],
    },
    "forwarding": {
        "default_timeout": 30,
        "default_retry_count": 3,
        "default_retry_delay": 5,
        "max_concurrent_forwards": 10,
        "queue_size": 1000,
    },
    "logging": {
        "level": "INFO",
        "file": "data/logs/webhookforge.log",
        "max_size_mb": 10,
        "backup_count": 5,
        "console": True,
    },
    "templates": {
        "dir": "config/templates",
    },
}


class ConfigManager:
    """Manages WebhookForge configuration."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._default_config_path()
        self._config: Dict[str, Any] = {}
        self.load()

    @staticmethod
    def _default_config_path() -> str:
        """Get default config file path."""
        paths = [
            Path(os.environ.get("WEBHOOKFORGE_CONFIG", "")),
            Path.cwd() / "config" / "webhookforge.yaml",
            Path.home() / ".webhookforge" / "config.yaml",
        ]
        for p in paths:
            if p.exists():
                return str(p)
        return str(Path.cwd() / "config" / "webhookforge.yaml")

    def load(self) -> Dict[str, Any]:
        """Load configuration from file, falling back to defaults."""
        config_file = Path(self.config_path)
        if config_file.exists():
            try:
                with open(config_file, "r", encoding="utf-8") as f:
                    if config_file.suffix in (".yaml", ".yml"):
                        self._config = yaml.safe_load(f) or {}
                    elif config_file.suffix == ".json":
                        self._config = json.load(f)
                    else:
                        self._config = yaml.safe_load(f) or {}
            except Exception:
                self._config = {}
        self._merge_defaults()
        return self._config

    def _merge_defaults(self) -> None:
        """Merge user config with defaults (defaults as fallback)."""
        merged = DEFAULT_CONFIG.copy()
        self._deep_merge(merged, self._config)
        self._config = merged

    @staticmethod
    def _deep_merge(base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                base[key] = ConfigManager._deep_merge(base[key], value)
            else:
                base[key] = value
        return base

    def save(self, path: Optional[str] = None) -> None:
        """Save current config to file."""
        save_path = Path(path or self.config_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        with open(save_path, "w", encoding="utf-8") as f:
            yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value by dot-separated key."""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """Set a config value by dot-separated key."""
        keys = key.split(".")
        config = self._config
        for k in keys[:-1]:
            if k not in config or not isinstance(config[k], dict):
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    @property
    def server_host(self) -> str:
        return self.get("server.host", "0.0.0.0")

    @property
    def server_port(self) -> int:
        return int(self.get("server.port", 9090))

    @property
    def server_debug(self) -> bool:
        return bool(self.get("server.debug", False))

    @property
    def storage_path(self) -> str:
        return self.get("storage.path", "data/webhooks.json")

    @property
    def max_messages(self) -> int:
        return int(self.get("storage.max_messages", 1000))

    @property
    def log_level(self) -> str:
        return self.get("logging.level", "INFO")

    @property
    def log_file(self) -> str:
        return self.get("logging.file", "")

    @property
    def default_timeout(self) -> int:
        return int(self.get("forwarding.default_timeout", 30))

    @property
    def default_retry_count(self) -> int:
        return int(self.get("forwarding.default_retry_count", 3))

    def to_dict(self) -> Dict[str, Any]:
        """Return full config as dictionary."""
        return self._config.copy()
