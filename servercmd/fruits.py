"""服务器水果图标自动分配。"""

from __future__ import annotations

import hashlib

FRUITS = [
    "🍎", "🍊", "🍋", "🍌", "🍉", "🍇", "🍓", "🍑",
    "🥝", "🍍", "🥭", "🍒", "🫐", "🍈", "🍐", "🥥",
]

LOCAL_FRUIT = "💻"


def fruit_for_id(server_id: str, is_local: bool = False) -> str:
    if is_local:
        return LOCAL_FRUIT
    digest = hashlib.md5(server_id.encode("utf-8")).hexdigest()
    return FRUITS[int(digest[:8], 16) % len(FRUITS)]
