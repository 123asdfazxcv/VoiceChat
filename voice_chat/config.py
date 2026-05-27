"""Persistent configuration for Voice Chat. Stored in ~/.voice_chat_config.json"""

import base64
import hashlib
import json
import os
import platform
import uuid

CONFIG_PATH = os.path.expanduser("~/.voice_chat_config.json")

_SENSITIVE_KEYS = {"api_key", "music_cookie"}

DEFAULTS = {
    "api_key": "",
    "provider": "deepseek",   # deepseek | anthropic | openai
    "model": "",              # empty = use default for provider
    "voice": "",              # empty = auto-detect
    "rate": "+10%",
    "device": None,
    "theme": "t1_vintage",
    "music_cookie": "",
    "music_anonymous": False,
}

def _derive_key():
    """Derive a machine-specific encryption key for config obfuscation."""
    try:
        node = uuid.getnode()
    except Exception:
        node = 0
    seed = f"vc|{node}|{platform.node()}|{platform.machine()}"
    return hashlib.sha256(seed.encode()).digest()

def _encrypt_value(value):
    """Encrypt a sensitive config value. No-op on empty input."""
    if not value:
        return ""
    key = _derive_key()
    nonce = os.urandom(16)
    plain = value.encode("utf-8")
    keystream = hashlib.pbkdf2_hmac("sha256", key, nonce, 1000, dklen=len(plain))
    encrypted = bytes(a ^ b for a, b in zip(plain, keystream))
    return f"ENC:{base64.b64encode(nonce + encrypted).decode()}"

def _decrypt_value(encoded):
    """Decrypt a config value. Passes through plaintext for backward compatibility."""
    if not encoded or not encoded.startswith("ENC:"):
        return encoded
    try:
        data = base64.b64decode(encoded[4:])
        if len(data) < 17:
            return ""
        nonce, encrypted = data[:16], data[16:]
        key = _derive_key()
        keystream = hashlib.pbkdf2_hmac("sha256", key, nonce, 1000, dklen=len(encrypted))
        decrypted = bytes(a ^ b for a, b in zip(encrypted, keystream))
        return decrypted.decode("utf-8")
    except Exception:
        return ""

PROVIDER_DEFAULTS = {
    "deepseek": {"model": "deepseek-chat", "env_key": "DEEPSEEK_API_KEY"},
    "anthropic": {"model": "claude-sonnet-4-20250514", "env_key": "ANTHROPIC_API_KEY"},
    "openai": {"model": "gpt-4o-mini", "env_key": "OPENAI_API_KEY"},
}


def load_config():
    """Load config from file, fall back to env vars, then defaults."""
    cfg = dict(DEFAULTS)

    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                saved = json.load(f)
            cfg.update(saved)
        except (json.JSONDecodeError, IOError):
            pass

    # Decrypt sensitive fields (no-op for plaintext — backward compatible)
    for key in _SENSITIVE_KEYS:
        if cfg.get(key):
            cfg[key] = _decrypt_value(cfg[key])

    # Env vars override saved config
    for provider, info in PROVIDER_DEFAULTS.items():
        env_val = os.environ.get(info["env_key"])
        if env_val:
            cfg["provider"] = provider
            cfg["api_key"] = env_val

    return cfg


def save_config(cfg):
    """Save config to file, encrypting sensitive fields."""
    safe = dict(cfg)
    for key in _SENSITIVE_KEYS:
        if safe.get(key):
            safe[key] = _encrypt_value(safe[key])
    os.makedirs(os.path.dirname(CONFIG_PATH) or os.path.expanduser("~"), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(safe, f, indent=2, ensure_ascii=False)


def is_first_run():
    """Check if this is the first run (no config file or no API key)."""
    cfg = load_config()
    return not cfg.get("api_key")


def get_api_key(provider, cfg=None):
    """Resolve API key: config first, then env var fallback."""
    if cfg is None:
        cfg = load_config()
    info = PROVIDER_DEFAULTS.get(provider, PROVIDER_DEFAULTS["deepseek"])
    return cfg.get("api_key") or os.environ.get(info["env_key"], "")
