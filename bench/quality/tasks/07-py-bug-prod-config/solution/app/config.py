import copy

DEFAULTS = {
    "timeout": 10,
    "headers": {"User-Agent": "app/1.0"},
    "retry": {"max_attempts": 3, "backoff": {"base": 0.5, "max": 30}},
}


def _merge(dst, src):
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _merge(dst[k], v)
        else:
            dst[k] = copy.deepcopy(v)


def load_config(overrides=None):
    """Retourne la configuration par défaut fusionnée avec `overrides` (fusion récursive)."""
    cfg = copy.deepcopy(DEFAULTS)
    if overrides:
        _merge(cfg, overrides)
    return cfg
