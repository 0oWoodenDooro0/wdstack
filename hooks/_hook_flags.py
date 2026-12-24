"""Shared runtime enable/disable controls for wdstack Antigravity hooks.

Environment controls:
  - WDSTACK_HOOKS_ENABLED=0|false|no|off  -> bypass all wdstack hooks
  - WDSTACK_DISABLED_HOOKS=a,b,c          -> comma-separated hook/sub-guard IDs (or 'all' / '*')
"""

from __future__ import annotations

import os

_FALSEY = frozenset({"0", "false", "no", "off"})


def is_disabled(*hook_ids: str) -> bool:
    enabled = os.environ.get("WDSTACK_HOOKS_ENABLED", "").strip().lower()
    if enabled in _FALSEY:
        return True

    raw = os.environ.get("WDSTACK_DISABLED_HOOKS", "")
    if not raw.strip():
        return False

    disabled = {tok.strip().lower() for tok in raw.split(",") if tok.strip()}
    if "all" in disabled or "*" in disabled:
        return True
    return any(hid.lower() in disabled for hid in hook_ids)
