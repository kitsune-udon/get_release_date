"""設定と定数の定義。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class APIConfig:
    """MusicBrainz API関連の設定。"""

    base_url: str = "https://musicbrainz.org/ws/2"
    user_agent: str = (
        "ReleaseDateResolver/1.0 (https://github.com/example/release-date-resolver)"
    )
    timeout: int = 20
    sleep_sec: float = 1.0  # MusicBrainzの推奨レート: 1秒間隔
    max_retries: int = 3
    backoff_multiplier: int = 3
    search_limit: int = 25  # 検索結果として返される候補レコーディングの数

    # キャッシュ設定
    enable_cache: bool = True  # キャッシュを有効化
    cache_dir: str = ".cache"  # キャッシュディレクトリ
    cache_ttl_days: int = 30  # キャッシュの有効期限（日）


@dataclass(frozen=True)
class ScoringWeights:
    """スコアリングの重み設定。"""

    title_sim: float = 0.55
    artist_sim: float = 0.8  # アーティスト名の一致（コラボ表記の違いを許容）
    type: float = 6.0
    date: float = 8.0
    status: float = 1.0


@dataclass(frozen=True)
class TypeBonuses:
    """リリースタイプのスコアボーナス設定。"""

    single: float = 3.0
    ep: float = 2.0
    album: float = 3.0
    other: float = 0.0


@dataclass(frozen=True)
class PrecisionBonuses:
    """日付精度のスコアボーナス設定（高精度ほど高得点）。"""

    day: float = 3.0  # YYYY-MM-DD
    month: float = 1.0  # YYYY-MM
    year: float = -2.0  # YYYY
    none: float = -3.0  # 不明


@dataclass(frozen=True)
class SelectionConfig:
    """候補選択に関する設定。"""

    top_band_threshold: float = 10.0  # スコア差の許容範囲
    official_status_bonus: float = 10.0  # Official releaseのボーナス


@dataclass(frozen=True)
class VariantDetection:
    """バリエーション版の検出設定。"""

    keywords: tuple[str, ...] = (
        "without vocals",
        "instrumental",
        "off vocal",
        "karaoke",
        "backing track",
        "tv size",
        "tv edit",
        "anime size",
        "short ver",
        "remix",
        "mix",
        "cover",
        "live",
        "acoustic",
        "remaster",
    )
    penalty: float = 100.0  # バリエーション版のペナルティ


@dataclass(frozen=True)
class SecondaryTypeFilter:
    """除外すべきsecondary typeの設定。"""

    excluded_types: tuple[str, ...] = (
        "Compilation",
        "Live",
        "Remix",
        "DJ-mix",
    )


@dataclass(frozen=True)
class Constants:
    """その他の定数。"""

    # 日付精度のランク（低い方が優先）
    precision_rank: dict[str, int] = None  # type: ignore[assignment]

    # 日付情報がない場合のデフォルト値
    default_date_year: int = 9999
    default_date_month: int = 12
    default_date_day: int = 31

    def __post_init__(self) -> None:
        if self.precision_rank is None:
            object.__setattr__(
                self, "precision_rank", {"day": 0, "month": 1, "year": 2, "none": 3}
            )


# グローバルインスタンス
API = APIConfig()
WEIGHTS = ScoringWeights()
TYPE_BONUS = TypeBonuses()
PRECISION_BONUS = PrecisionBonuses()
SELECTION = SelectionConfig()
VARIANT = VariantDetection()
SECONDARY_FILTER = SecondaryTypeFilter()
CONST = Constants()
