"""YAML / Pydantic configuration loader utilities."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

_ENV_VAR_PATTERN = re.compile(r"\$\{(\w+)\}")


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file and return its contents as a dict.

    Args:
        path: Path to the YAML file.

    Returns:
        Parsed YAML content.

    Raises:
        FileNotFoundError: If *path* does not exist.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Config file not found: {p}")
    with p.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def resolve_config_path(filename: str, base_dir: str | Path | None = None) -> Path:
    """Resolve a config filename relative to the project ``config/`` directory.

    Args:
        filename: Config file name (e.g. ``asset_universe.yaml``).
        base_dir: Override base directory. If *None*, walks up to find ``config/``.

    Returns:
        Resolved :class:`Path`.
    """
    if base_dir is not None:
        return Path(base_dir) / filename

    # Walk up from this file to find config/
    current = Path(__file__).resolve()
    for parent in current.parents:
        candidate = parent / "config" / filename
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Cannot locate config/{filename} from {current}")


def _resolve_string(value: str) -> str:
    """Replace ``${VAR_NAME}`` placeholders in *value* with environment variables.

    If the entire string is a single placeholder (e.g. ``"${MY_VAR}"``), the
    raw environment-variable value is returned as-is (preserving non-string
    types when the caller converts).  If the placeholder is embedded inside a
    larger string, a string substitution is performed.
    """
    match = _ENV_VAR_PATTERN.fullmatch(value)
    if match:
        return os.environ.get(match.group(1), "")
    return _ENV_VAR_PATTERN.sub(
        lambda m: os.environ.get(m.group(1), ""), value
    )


def resolve_env_vars(config: Any) -> Any:
    """Recursively resolve ``${VAR_NAME}`` environment-variable placeholders.

    Walks through dicts and lists, replacing any string value that contains
    ``${VAR_NAME}`` with the corresponding value from ``os.environ``.

    Args:
        config: A configuration value (dict, list, str, or other scalar).

    Returns:
        A new configuration tree with all ``${VAR_NAME}`` placeholders
        resolved.  Non-string scalars are returned unchanged.

    Example::

        >>> os.environ["MY_TOKEN"] = "secret"
        >>> resolve_env_vars({"key": "${MY_TOKEN}", "n": 42})
        {'key': 'secret', 'n': 42}
    """
    if isinstance(config, dict):
        return {k: resolve_env_vars(v) for k, v in config.items()}
    if isinstance(config, list):
        return [resolve_env_vars(item) for item in config]
    if isinstance(config, str):
        return _resolve_string(config)
    return config
