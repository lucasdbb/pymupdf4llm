"""Scraper falso para testar a interface sem tocar no Instagram (DEMO_MODE=true).

Gera listas determinísticas por username e simula pequenas mudanças a cada
chamada, para que a aba de "mudanças" tenha o que mostrar.
"""
from __future__ import annotations

import hashlib
import random

from models import ProfileInfo, UserEntry

_NAMES = [
    "Ana Souza", "Bruno Lima", "Carla Dias", "Diego Rocha", "Elisa Prado",
    "Fabio Nunes", "Gabi Melo", "Heitor Reis", "Iara Castro", "João Pedro",
    "Karen Alves", "Leo Martins", "Marina Cruz", "Nico Barros", "Olivia Ramos",
    "Paulo Sena", "Quésia Braz", "Rafa Torres", "Sofia Leal", "Tiago Moura",
]

_call_counter: dict[str, int] = {}


def _seed(username: str, kind: str) -> int:
    return int(hashlib.md5(f"{username}:{kind}".encode()).hexdigest()[:8], 16)


def _avatar(seed: str) -> str:
    """SVG inline (data URI) — funciona sem acesso à internet."""
    hue = _seed(seed, "hue") % 360
    initial = seed[:1].upper() or "?"
    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
        f"<circle cx='32' cy='32' r='32' fill='hsl({hue},60%,45%)'/>"
        f"<text x='32' y='41' text-anchor='middle' font-family='sans-serif' "
        f"font-size='28' fill='white'>{initial}</text></svg>"
    )
    return "data:image/svg+xml;utf8," + svg.replace("#", "%23").replace("'", "%27")


class DemoScraper:
    def get_profile(self, username: str) -> ProfileInfo:
        rnd = random.Random(_seed(username, "profile"))
        return ProfileInfo(
            username=username,
            user_id=rnd.randint(10_000_000, 99_999_999),
            full_name=rnd.choice(_NAMES),
            profile_pic_url=_avatar(username),
            is_private=False,
            is_verified=rnd.random() < 0.2,
            followers_count=rnd.randint(300, 50_000),
            following_count=rnd.randint(100, 2_000),
        )

    def get_followers(self, username: str, limit: int) -> list[UserEntry]:
        return self._list(username, "followers", limit)

    def get_following(self, username: str, limit: int) -> list[UserEntry]:
        return self._list(username, "following", limit)

    def _list(self, username: str, kind: str, limit: int) -> list[UserEntry]:
        key = f"{username}:{kind}"
        n = _call_counter.get(key, 0)
        _call_counter[key] = n + 1
        rnd = random.Random(_seed(username, kind))
        size = min(limit, 40)
        # Base estável para o perfil
        base = [self._entry(rnd, f"{kind}_{i}") for i in range(size + 10)]
        # A cada nova chamada "entra" um perfil novo no topo e "sai" um do meio
        head = [self._entry(random.Random(_seed(key, str(n + i))), f"novo_{n}_{i}") for i in range(n)]
        result = head + base
        if n > 0:
            del result[len(result) // 2]
        return result[:size]

    @staticmethod
    def _entry(rnd: random.Random, tag: str) -> UserEntry:
        name = rnd.choice(_NAMES)
        handle = name.lower().replace(" ", ".") + str(rnd.randint(1, 999))
        return UserEntry(
            username=handle,
            user_id=rnd.randint(1_000_000, 9_999_999),
            full_name=name,
            profile_pic_url=_avatar(handle),
            is_private=rnd.random() < 0.3,
            is_verified=rnd.random() < 0.05,
        )
