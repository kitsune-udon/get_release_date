"""MusicBrainz API操作。"""

from __future__ import annotations

import re
from typing import Any

from .config import API
from .http_client import mb_get
from .utils import escape_lucene


def split_artists(artist: str) -> list[str]:
    """アーティスト名を複数のアーティストに分割する。"""
    # 一般的なアーティスト区切り文字で分割:
    # - スペース（全角・半角）
    # - カンマ（、,）、セミコロン（;；）
    # - 「×」「&」「＆」「/」「／」「・」（コラボ表記）
    # - 括弧（()（））内のアーティスト名も抽出
    # 例: "May'n/中島愛" → ["May'n", "中島愛"]
    # 例: "TOKOTOKO(西沢さんP)" → ["TOKOTOKO", "西沢さんP"]
    separators = r"[\s、,;；×&＆/／・()\(\)（）]+"
    artists = re.split(separators, artist.strip())
    return [a.strip() for a in artists if a.strip()]


def search_recordings(
    title: str, artist: str, limit: int | None = None, inc: str = ""
) -> list[dict[str, Any]]:
    """楽曲を検索する。複数アーティストの場合はORで検索する。"""
    if limit is None:
        limit = API.search_limit

    title_escaped = escape_lucene(title)

    # アーティスト名を分割
    artists = split_artists(artist)

    # 複数アーティストの場合はORで検索
    if len(artists) > 1:
        artist_queries = " OR ".join(f'artist:"{escape_lucene(a)}"' for a in artists)
        query = f'recording:"{title_escaped}" AND ({artist_queries})'
    else:
        artist_escaped = escape_lucene(artist)
        query = f'recording:"{title_escaped}" AND artist:"{artist_escaped}"'

    params = {"query": query, "fmt": "json", "limit": str(limit)}
    if inc:
        params["inc"] = inc

    data = mb_get("/recording", params)
    return data.get("recordings", []) or []


def fetch_recording_with_releases(recording_id: str) -> dict[str, Any]:
    """楽曲の詳細情報（リリース情報を含む）を取得する。"""
    inc = "releases+release-groups+artist-credits"
    return mb_get(f"/recording/{recording_id}", {"inc": inc, "fmt": "json"})


def get_primary_type(rg: dict[str, Any]) -> str:
    """リリースグループのプライマリータイプを取得する。"""
    return rg.get("primary-type") or rg.get("primary_type") or "Other"


def get_secondary_types(rg: dict[str, Any]) -> frozenset[str]:
    """リリースグループのセカンダリータイプを取得する。"""
    types = rg.get("secondary-types") or rg.get("secondary_types") or []
    if isinstance(types, list):
        return frozenset(str(t) for t in types)
    return frozenset()


def get_artist_credit(rec: dict[str, Any]) -> str:
    """レコーディングのアーティストクレジットを文字列として取得する。"""
    credits = rec.get("artist-credit") or rec.get("artist_credit") or []
    names = []
    for credit in credits:
        if isinstance(credit, dict):
            name = credit.get("name")
            if name:
                names.append(str(name))
    return " ".join(names).strip()
