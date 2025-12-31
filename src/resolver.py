"""リリース日の解決処理。"""

from __future__ import annotations

from .models import Info, Result
from .musicbrainz import search_recordings
from .scoring import build_candidates, choose_best_candidate


def resolve_release_date(title: str, artist: str) -> Result:
    """
    楽曲のリリース日を解決する。

    Args:
        title: 曲名
        artist: アーティスト名

    Returns:
        Result: 検索結果
    """
    # releases情報を含めて検索（クエリ回数を削減）
    recordings = search_recordings(
        title, artist, inc="releases+release-groups+artist-credits"
    )
    all_candidates = []

    for rec in recordings:
        rec_id = rec.get("id", "")
        if not rec_id:
            continue
        # 既にrelease情報が含まれているのでそのまま使用
        all_candidates.extend(build_candidates(title, artist, rec))

    best = choose_best_candidate(all_candidates)
    if not best:
        return Result(
            status="NO_MATCH",
            release_date="",
            mb_title="",
            mb_artist="",
            info=None,
        )

    release_date = best.release_date.raw or ""

    info = Info(
        score=best.score,
        title_similarity=best.title_sim,
        artist_similarity=best.artist_sim,
        primary_type=best.rg_primary_type,
        date_precision=best.release_date.precision,
        release_date=release_date,
        release_title=best.release_title,
        release_group_title=best.rg_title,
        artist_credit=best.artist_credit,
    )

    return Result(
        status="OK",
        release_date=release_date,
        mb_title=best.recording_title,
        mb_artist=best.artist_credit,
        info=info,
    )
