"""Scraper via Apify — sem login na sua conta do Instagram.

Listas de seguidores/seguidos: actor oficial
`apify/instagram-followers-following-scraper` (só perfis públicos, cobra por
perfil devolvido, ordem "newest-first" como o Instagram entrega).

Cartão do perfil (contagens, foto): o actor acima não devolve isso, então usamos
o endpoint público do Instagram (grátis, mas com rate limit agressivo) e, se
ele falhar, o actor oficial `apify/instagram-profile-scraper`.

Fluxo de um actor: POST /acts/{actor}/runs -> poll /actor-runs/{id} até
terminar -> GET /datasets/{id}/items. Preferimos isso ao endpoint "run-sync"
porque ele desiste em 5 min e listas grandes podem passar disso.
"""
from __future__ import annotations

import logging
import time
from typing import Any

import requests

import config
from models import ProfileInfo, UserEntry
from scraper import ScraperError

log = logging.getLogger(__name__)

APIFY_API = "https://api.apify.com/v2"
_IG_PROFILE_URL = "https://www.instagram.com/api/v1/users/web_profile_info/"
_IG_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "x-ig-app-id": "936619743392459",
}
_TERMINAL = {"SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"}
_POLL_SECS = 3


class _ProfileNotFound(ScraperError):
    """Perfil inexistente — não adianta tentar outro provedor."""


def _to_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _actor_path(actor: str) -> str:
    """`apify/nome` -> `apify~nome` (formato que a API espera na URL)."""
    return actor.strip().replace("/", "~")


class ApifyScraper:
    def __init__(self, apify_session: requests.Session | None = None,
                 ig_session: requests.Session | None = None) -> None:
        # Duas sessões de propósito: o token da Apify NUNCA pode ir para o Instagram.
        self.apify = apify_session or requests.Session()
        self.ig = ig_session or requests.Session()
        self.ig.headers.update(_IG_HEADERS)

    # -- perfil -------------------------------------------------------------
    def get_profile(self, username: str) -> ProfileInfo:
        try:
            return self._profile_public(username)
        except _ProfileNotFound:
            raise
        except ScraperError as exc:
            log.info("Perfil público falhou (%s); usando actor da Apify", exc)
        return self._profile_apify(username)

    def _profile_public(self, username: str) -> ProfileInfo:
        try:
            resp = self.ig.get(_IG_PROFILE_URL, params={"username": username}, timeout=15)
        except requests.RequestException as exc:
            raise ScraperError(f"Instagram inacessível: {exc}") from exc
        if resp.status_code == 404:
            raise _ProfileNotFound(f"Perfil @{username} não existe")
        try:
            body = resp.json()
        except ValueError as exc:
            raise ScraperError(f"Instagram respondeu {resp.status_code} sem JSON") from exc
        if resp.status_code != 200 or body.get("status") == "fail":
            raise ScraperError(body.get("message") or f"Instagram respondeu {resp.status_code}")
        user = (body.get("data") or {}).get("user")
        if not user:
            raise _ProfileNotFound(f"Perfil @{username} não existe")
        return ProfileInfo(
            username=user.get("username") or username,
            user_id=_to_int(user.get("id")),
            full_name=user.get("full_name") or "",
            profile_pic_url=user.get("profile_pic_url_hd") or user.get("profile_pic_url") or "",
            is_private=bool(user.get("is_private")),
            is_verified=bool(user.get("is_verified")),
            followers_count=_to_int((user.get("edge_followed_by") or {}).get("count")),
            following_count=_to_int((user.get("edge_follow") or {}).get("count")),
        )

    def _profile_apify(self, username: str) -> ProfileInfo:
        items = self._run_actor(config.APIFY_PROFILE_ACTOR, {"usernames": [username]}, max_items=1)
        if not items or items[0].get("error"):
            raise _ProfileNotFound(f"Perfil @{username} não encontrado pela Apify")
        u = items[0]
        return ProfileInfo(
            username=u.get("username") or username,
            user_id=_to_int(u.get("id")),
            full_name=u.get("fullName") or "",
            profile_pic_url=u.get("profilePicUrlHD") or u.get("profilePicUrl") or "",
            is_private=bool(u.get("private")),
            is_verified=bool(u.get("verified")),
            followers_count=_to_int(u.get("followersCount")),
            following_count=_to_int(u.get("followsCount")),
        )

    # -- listas -------------------------------------------------------------
    def get_followers(self, username: str, limit: int) -> list[UserEntry]:
        return self._list(username, "followers", limit)

    def get_following(self, username: str, limit: int) -> list[UserEntry]:
        return self._list(username, "following", limit)

    def _list(self, username: str, kind: str, limit: int) -> list[UserEntry]:
        payload = {"usernames": [username], "dataToScrape": kind, "resultsLimit": limit}
        items = self._run_actor(config.APIFY_ACTOR, payload, max_items=limit)

        entries: list[UserEntry] = []
        seen: set[str] = set()
        for it in items:
            if it.get("error"):
                raise ScraperError(f"Apify: {it.get('errorDescription') or it['error']}")
            handle = it.get("username")
            uid = str(it.get("userId") or it.get("id") or handle or "")
            if not handle or uid in seen:
                continue
            seen.add(uid)
            entries.append(
                UserEntry(
                    username=handle,
                    user_id=_to_int(it.get("userId") or it.get("id")),
                    full_name=it.get("fullName") or "",
                    profile_pic_url=it.get("profilePicUrl") or "",
                    is_private=bool(it.get("isPrivate")),
                    is_verified=bool(it.get("isVerified")),
                )
            )

        if not entries:
            # O actor não explica o vazio; o motivo mais comum é perfil privado.
            try:
                is_private = self.get_profile(username).is_private
            except _ProfileNotFound:
                raise
            except ScraperError:
                is_private = False  # sem como confirmar; devolve vazio mesmo
            if is_private:
                raise ScraperError(
                    f"@{username} é privado — a Apify só lê listas de perfis públicos"
                )
            log.warning("Apify devolveu 0 itens para @%s (%s)", username, kind)
        return entries

    # -- Apify --------------------------------------------------------------
    def _run_actor(self, actor: str, payload: dict, max_items: int) -> list[dict]:
        if not config.APIFY_TOKEN:
            raise ScraperError("APIFY_TOKEN não configurado no .env")
        headers = {"Authorization": f"Bearer {config.APIFY_TOKEN}"}
        path = _actor_path(actor)
        timeout = config.APIFY_TIMEOUT_SECS

        run = self._api(
            "POST",
            f"{APIFY_API}/acts/{path}/runs",
            headers=headers,
            json=payload,
            # maxItems limita a COBRANÇA também: nunca pagamos além do pedido.
            params={"maxItems": max_items, "timeout": timeout},
        )["data"]
        run_id, dataset_id = run["id"], run["defaultDatasetId"]
        log.info("Apify run %s iniciado (%s, maxItems=%s)", run_id, actor, max_items)

        deadline = time.monotonic() + timeout + 30
        status = run.get("status", "RUNNING")
        while status not in _TERMINAL:
            if time.monotonic() > deadline:
                raise ScraperError(f"Apify: run {run_id} não terminou em {timeout}s")
            time.sleep(_POLL_SECS)
            run = self._api("GET", f"{APIFY_API}/actor-runs/{run_id}", headers=headers)["data"]
            status = run.get("status", status)

        if status != "SUCCEEDED":
            msg = run.get("statusMessage") or status
            raise ScraperError(f"Apify: run {run_id} terminou com {status} — {msg}")

        items = self._api(
            "GET",
            f"{APIFY_API}/datasets/{dataset_id}/items",
            headers=headers,
            params={"clean": "true", "limit": max_items},
        )
        return items if isinstance(items, list) else []

    def _api(self, method: str, url: str, **kwargs: Any) -> Any:
        kwargs.setdefault("timeout", 60)
        try:
            resp = self.apify.request(method, url, **kwargs)
        except requests.RequestException as exc:
            raise ScraperError(f"Erro ao falar com a Apify: {exc}") from exc
        if resp.status_code == 401:
            raise ScraperError("APIFY_TOKEN inválido ou expirado")
        if resp.status_code in (402, 403):
            raise ScraperError("Apify recusou a cobrança — verifique créditos/limite de gastos da conta")
        if resp.status_code == 404:
            raise ScraperError(f"Apify: recurso não encontrado ({url.removeprefix(APIFY_API)})")
        if resp.status_code >= 400:
            detail = ""
            try:
                detail = resp.json().get("error", {}).get("message", "")
            except ValueError:
                pass
            raise ScraperError(f"Apify respondeu {resp.status_code}: {detail or resp.text[:200]}")
        try:
            return resp.json()
        except ValueError as exc:
            raise ScraperError("Apify respondeu sem JSON") from exc
