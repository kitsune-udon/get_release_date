"""データモデルの定義。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class ParsedDate:
    """パースされた日付情報。"""

    raw: str
    precision: str  # "day" | "month" | "year" | "none"
    value: Optional[date]


@dataclass
class Candidate:
    """リリース候補。"""

    recording_id: str
    recording_title: str
    artist_credit: str
    release_id: str
    release_title: str
    release_date: ParsedDate
    release_status: str  # Official/Promotional/Bootleg/Pseudo-Release/空
    rg_id: str
    rg_title: str
    rg_primary_type: str
    rg_secondary_types: frozenset[str]
    title_sim: float
    artist_sim: float
    date_score: float
    type_score: float
    status_score: float
    score: float


@dataclass(frozen=True)
class Info:
    """リリース日解決の詳細情報（immutable）。"""

    score: float  # 総合スコア
    title_similarity: float  # 曲名の類似度（0-100）
    artist_similarity: float  # アーティスト名の類似度（0-100）
    primary_type: str  # リリースグループの主タイプ（Single/Album/EP等）
    date_precision: str  # 日付精度（day/month/year/none）
    release_date: str  # リリース日（release.date）
    release_title: str  # リリースタイトル
    release_group_title: str  # リリースグループタイトル
    artist_credit: str  # アーティストクレジット


@dataclass(frozen=True)
class Result:
    """resolve_release_dateの結果（immutable）。"""

    status: str  # "OK" | "NG"
    release_date: str  # YYYY-MM-DD形式の日付（見つからない場合は空文字列）
    mb_title: str  # MusicBrainzから取得した曲名
    mb_artist: str  # MusicBrainzから取得したアーティスト名
    info: Optional[Info]  # 詳細情報（候補が見つからない場合はNone）
