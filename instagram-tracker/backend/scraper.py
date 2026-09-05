"""Scraper do Instagram baseado em instaloader.

O Instagram só expõe listas de seguidores/seguidos para usuários logados, então
usamos a sessão da SUA conta (criada com `instaloader --login`). As listas vêm
na ordem que o Instagram devolve, que é da mais recente para a mais antiga —
o mesmo truque usado por ferramentas como o DolphinRadar.
"""
from __future__ import annotations

import itertools
import logging

import instaloader

import config
from models import ProfileInfo, UserEntry

log = logging.getLogger(__name__)


class ScraperError(Exception):
    """Erro amigável para a API devolver ao usuário."""


class InstagramScraper:
    def __init__(self) -> None:
        self._loader: instaloader.Instaloader | None = None

    # -- sessão -------------------------------------------------------------
    @property
    def loader(self) -> instaloader.Instaloader:
        if self._loader is None:
            self._loader = self._create_loader()
        return self._loader

    def _create_loader(self) -> instaloader.Instaloader:
        loader = instaloader.Instaloader(
            download_pictures=False,
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=False,
            save_metadata=False,
            compress_json=False,
            quiet=True,
            # Padrão é 3 tentativas com esperas de minutos entre elas — a API
            # ficaria "muda". Com 2, o rate limit vira erro visível rápido.
            max_connection_attempts=2,
        )
        if not config.IG_USERNAME:
            raise ScraperError("IG_USERNAME não configurado no .env")
        if not config.IG_SESSION_FILE.exists():
            raise ScraperError(
                f"Arquivo de sessão não encontrado em {config.IG_SESSION_FILE}. "
                f"Rode: instaloader --login {config.IG_USERNAME} "
                f"--sessionfile {config.IG_SESSION_FILE}"
            )
        try:
            loader.load_session_from_file(config.IG_USERNAME, str(config.IG_SESSION_FILE))
        except Exception as exc:  # noqa: BLE001
            raise ScraperError(f"Falha ao carregar sessão do Instagram: {exc}") from exc
        log.info("Sessão do Instagram carregada para @%s", config.IG_USERNAME)
        return loader

    # -- consultas ----------------------------------------------------------
    def _profile(self, username: str) -> instaloader.Profile:
        try:
            return instaloader.Profile.from_username(self.loader.context, username)
        except instaloader.exceptions.ProfileNotExistsException as exc:
            raise ScraperError(f"Perfil @{username} não existe") from exc
        except instaloader.exceptions.ConnectionException as exc:
            raise ScraperError(f"Erro de conexão com o Instagram: {exc}") from exc

    def get_profile(self, username: str) -> ProfileInfo:
        p = self._profile(username)
        return ProfileInfo(
            username=p.username,
            user_id=p.userid,
            full_name=p.full_name or "",
            profile_pic_url=p.profile_pic_url,
            is_private=p.is_private,
            is_verified=p.is_verified,
            followers_count=p.followers,
            following_count=p.followees,
        )

    def get_followers(self, username: str, limit: int) -> list[UserEntry]:
        p = self._profile(username)
        self._check_access(p)
        return self._collect(p.get_followers(), limit)

    def get_following(self, username: str, limit: int) -> list[UserEntry]:
        p = self._profile(username)
        self._check_access(p)
        return self._collect(p.get_followees(), limit)

    # -- helpers ------------------------------------------------------------
    @staticmethod
    def _check_access(p: instaloader.Profile) -> None:
        if p.is_private and not p.followed_by_viewer and p.username != config.IG_USERNAME:
            raise ScraperError(
                f"@{p.username} é privado e sua conta não o segue — sem acesso às listas"
            )

    @staticmethod
    def _collect(iterator, limit: int) -> list[UserEntry]:
        entries: list[UserEntry] = []
        try:
            for p in itertools.islice(iterator, limit):
                entries.append(
                    UserEntry(
                        username=p.username,
                        user_id=p.userid,
                        full_name=p.full_name or "",
                        profile_pic_url=p.profile_pic_url,
                        is_private=p.is_private,
                        is_verified=p.is_verified,
                    )
                )
        except instaloader.exceptions.LoginRequiredException as exc:
            raise ScraperError("Sessão expirada — faça login novamente com o instaloader") from exc
        except instaloader.exceptions.TooManyRequestsException as exc:
            raise ScraperError(
                "Instagram limitou as requisições (rate limit). Aguarde alguns minutos."
            ) from exc
        except instaloader.exceptions.ConnectionException as exc:
            raise ScraperError(f"Erro de conexão com o Instagram: {exc}") from exc
        return entries
