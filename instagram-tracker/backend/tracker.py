"""Regras de negócio: cache de snapshots, diffs (novos/perdidos) e mútuos."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import config
from database import Database
from models import Kind, UserEntry


class Tracker:
    def __init__(self, scraper, db: Database) -> None:
        self.scraper = scraper
        self.db = db

    # -- listas recentes ----------------------------------------------------
    def recent(self, target: str, kind: Kind, limit: int, refresh: bool = False) -> dict:
        """Lista mais recente (do topo = mais novo). Reaproveita snapshot dentro do TTL."""
        target = target.lower().lstrip("@")
        snap = self._fresh_snapshot(target, kind)
        if snap is None or refresh:
            entries = self._scrape(target, kind, max(limit, config.SCRAPE_LIMIT))
            snapshot_id = self.db.save_snapshot(target, kind, entries)
            snap = self.db.latest_snapshots(target, kind, 1)[0]
            snap["id"] = snapshot_id
            from_cache = False
        else:
            entries = self.db.snapshot_entries(snap["id"])
            from_cache = True

        mutual = self._mutual_set(target, kind)
        items = [
            {**e.to_dict(), "position": i + 1, "is_mutual": e.username in mutual}
            for i, e in enumerate(entries[:limit])
        ]
        return {
            "target": target,
            "kind": kind,
            "taken_at": snap["taken_at"],
            "from_cache": from_cache,
            "total_in_snapshot": snap["total"],
            "items": items,
        }

    # -- mudanças -----------------------------------------------------------
    def changes(self, target: str, kind: Kind) -> dict:
        """Compara os dois últimos snapshots: quem entrou e quem saiu."""
        target = target.lower().lstrip("@")
        snaps = self.db.latest_snapshots(target, kind, 2)
        if len(snaps) < 2:
            return {
                "target": target,
                "kind": kind,
                "has_comparison": False,
                "message": "É preciso pelo menos 2 snapshots para comparar. Clique em atualizar mais tarde.",
                "added": [],
                "removed": [],
            }
        newest, previous = snaps
        new_entries = {e.username: e for e in self.db.snapshot_entries(newest["id"])}
        old_entries = {e.username: e for e in self.db.snapshot_entries(previous["id"])}
        added = [new_entries[u].to_dict() for u in new_entries if u not in old_entries]
        removed = [old_entries[u].to_dict() for u in old_entries if u not in new_entries]
        return {
            "target": target,
            "kind": kind,
            "has_comparison": True,
            "current_snapshot": newest,
            "previous_snapshot": previous,
            "added": added,
            "removed": removed,
        }

    # -- helpers ------------------------------------------------------------
    def _fresh_snapshot(self, target: str, kind: Kind) -> dict | None:
        snaps = self.db.latest_snapshots(target, kind, 1)
        if not snaps:
            return None
        taken = datetime.fromisoformat(snaps[0]["taken_at"])
        if taken.tzinfo is None:
            taken = taken.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) - taken > timedelta(minutes=config.CACHE_TTL_MINUTES):
            return None
        return snaps[0]

    def _scrape(self, target: str, kind: Kind, limit: int) -> list[UserEntry]:
        if kind == "followers":
            return self.scraper.get_followers(target, limit)
        return self.scraper.get_following(target, limit)

    def _mutual_set(self, target: str, kind: Kind) -> set[str]:
        """Usernames presentes na lista oposta mais recente (segue de volta)."""
        other: Kind = "following" if kind == "followers" else "followers"
        snaps = self.db.latest_snapshots(target, other, 1)
        if not snaps:
            return set()
        return {e.username for e in self.db.snapshot_entries(snaps[0]["id"])}
