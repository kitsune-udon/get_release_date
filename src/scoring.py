"""スコアリングロジック。"""

from __future__ import annotations

from datetime import date
from typing import Any, Optional

from .config import (
    CONST,
    PRECISION_BONUS,
    SECONDARY_FILTER,
    SELECTION,
    TYPE_BONUS,
    VARIANT,
    WEIGHTS,
)
from .models import Candidate
from .musicbrainz import get_artist_credit, get_primary_type, get_secondary_types
from .utils import parse_date, similarity, norm_text


def calculate_base_score(
    title_sim: float,
    artist_sim: float,
    type_score: float,
    date_score: float,
    status_score: float,
    variant_penalty: float,
) -> float:
    """
    基本スコアを計算する。

    Args:
        title_sim: タイトル類似度（0-100）
        artist_sim: アーティスト類似度（0-100）
        type_score: タイプボーナススコア
        date_score: 日付精度スコア
        status_score: ステータスボーナススコア
        variant_penalty: バリエーション版ペナルティ

    Returns:
        計算された総合スコア
    """
    return (
        WEIGHTS.title_sim * title_sim
        + WEIGHTS.artist_sim * artist_sim
        + WEIGHTS.type * type_score
        + WEIGHTS.date * date_score
        + WEIGHTS.status * status_score
        - variant_penalty
    )


def has_variant_keyword(text: str) -> bool:
    """曲名にバリエーションキーワードが含まれているか判定する。"""
    normalized = norm_text(text)
    return any(keyword in normalized for keyword in VARIANT.keywords)


def build_candidates(
    query_title: str, query_artist: str, recording: dict[str, Any]
) -> list[Candidate]:
    """楽曲情報からリリース候補のリストを作成する。"""
    rec_id = recording.get("id", "")
    rec_title = recording.get("title", "")
    artist_credit = get_artist_credit(recording)

    # recording levelのfirst-release-dateを取得（フォールバック用）
    first_release_date = recording.get("first-release-date", "")

    title_sim = similarity(query_title, rec_title)
    artist_sim = similarity(query_artist, artist_credit)

    candidates: list[Candidate] = []
    releases = recording.get("releases", []) or []

    for release in releases:
        rel_id = release.get("id", "")
        rel_title = release.get("title", "")
        # release dateが空の場合、recording levelのfirst-release-dateを使用
        rel_date_raw = release.get("date") or first_release_date or ""
        parsed_date = parse_date(rel_date_raw)

        rg = release.get("release-group") or release.get("release_group") or {}
        rg_id = rg.get("id", "")
        rg_title = rg.get("title", "")
        primary_type = get_primary_type(rg)
        secondary_types = get_secondary_types(rg)

        # 除外すべきsecondary typeをチェック
        if any(st in SECONDARY_FILTER.excluded_types for st in secondary_types):
            continue

        # release statusを確認（Official/Promotional/Bootleg/Pseudo-Release）
        release_status = release.get("status", "")
        status_score = (
            SELECTION.official_status_bonus if release_status == "Official" else 0.0
        )

        type_score = TYPE_BONUS.__dict__.get(primary_type.lower(), TYPE_BONUS.other)
        date_score = PRECISION_BONUS.__dict__.get(
            parsed_date.precision, PRECISION_BONUS.none
        )

        # バリエーション版（インストゥルメンタル等）のペナルティ
        variant_penalty = VARIANT.penalty if has_variant_keyword(rec_title) else 0.0

        # 総合スコアを計算
        score = calculate_base_score(
            title_sim=title_sim,
            artist_sim=artist_sim,
            type_score=type_score,
            date_score=date_score,
            status_score=status_score,
            variant_penalty=variant_penalty,
        )

        candidates.append(
            Candidate(
                recording_id=rec_id,
                recording_title=rec_title,
                artist_credit=artist_credit,
                release_id=rel_id,
                release_title=rel_title,
                release_date=parsed_date,
                release_status=release_status,
                rg_id=rg_id,
                rg_title=rg_title,
                rg_primary_type=primary_type,
                rg_secondary_types=secondary_types,
                title_sim=title_sim,
                artist_sim=artist_sim,
                date_score=date_score,
                type_score=type_score,
                status_score=status_score,
                score=score,
            )
        )

    return candidates


def choose_best_candidate(candidates: list[Candidate]) -> Optional[Candidate]:
    """最適なリリース候補を選択する。"""
    if not candidates:
        return None

    # スコアでソート
    sorted_candidates = sorted(candidates, key=lambda c: c.score, reverse=True)

    # スコアが近い候補の中から、日付精度と日付の早さで選択
    top = sorted_candidates[0]
    top_band = [
        c
        for c in sorted_candidates
        if (top.score - c.score) <= SELECTION.top_band_threshold
    ]

    def date_key(c: Candidate) -> tuple[int, date]:
        precision_rank = CONST.precision_rank.get(
            c.release_date.precision, CONST.precision_rank["none"]
        )
        date_value = c.release_date.value or date(
            CONST.default_date_year, CONST.default_date_month, CONST.default_date_day
        )
        return (precision_rank, date_value)

    return min(top_band, key=lambda c: (date_key(c), -c.score))
