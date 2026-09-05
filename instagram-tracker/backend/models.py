"""Tipos compartilhados entre scraper, banco e API."""
from dataclasses import dataclass, asdict
from typing import Literal

Kind = Literal["followers", "following"]


@dataclass
class ProfileInfo:
    username: str
    user_id: int
    full_name: str
    profile_pic_url: str
    is_private: bool
    is_verified: bool
    followers_count: int
    following_count: int

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class UserEntry:
    """Um perfil dentro de uma lista de seguidores/seguidos."""

    username: str
    user_id: int
    full_name: str
    profile_pic_url: str
    is_private: bool
    is_verified: bool

    def to_dict(self) -> dict:
        return asdict(self)
