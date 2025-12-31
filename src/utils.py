"""ユーティリティ関数。"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from difflib import SequenceMatcher
from typing import Optional

from .models import ParsedDate


def norm_text(s: str) -> str:
    """テキストを正規化する（NFKC正規化、小文字化、空白の正規化）。"""
    normalized = unicodedata.normalize("NFKC", s)
    return re.sub(r"\s+", " ", normalized.strip().lower())


def similarity(a: str, b: str) -> float:
    """2つの文字列の類似度を0-100で返す。"""
    a_norm, b_norm = norm_text(a), norm_text(b)
    if not a_norm or not b_norm:
        return 0.0
    return SequenceMatcher(None, a_norm, b_norm).ratio() * 100.0


def parse_date(raw: Optional[str]) -> ParsedDate:
    """
    日付文字列をパースする。

    YYYY-MM-DD -> 日精度
    YYYY-MM -> 月精度（月末日を使用）
    YYYY -> 年精度（12/31を使用）
    """
    if not raw:
        return ParsedDate(raw="", precision="none", value=None)

    raw = raw.strip()

    # YYYY-MM-DD
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        y, m, d = map(int, raw.split("-"))
        return ParsedDate(raw=raw, precision="day", value=date(y, m, d))

    # YYYY-MM
    if re.fullmatch(r"\d{4}-\d{2}", raw):
        y, m = map(int, raw.split("-"))
        # 月末日を計算（31日から28日まで逆順に試す）
        # 31日: 1,3,5,7,8,10,12月
        # 30日: 4,6,9,11月
        # 28/29日: 2月（閏年判定あり）
        last_day = 31
        for day in range(31, 27, -1):
            try:
                date(y, m, day)
                last_day = day
                break
            except ValueError:
                continue
        return ParsedDate(raw=raw, precision="month", value=date(y, m, last_day))

    # YYYY
    if re.fullmatch(r"\d{4}", raw):
        y = int(raw)
        return ParsedDate(raw=raw, precision="year", value=date(y, 12, 31))

    return ParsedDate(raw=raw, precision="none", value=None)


def escape_lucene(s: str) -> str:
    """Luceneクエリの特殊文字をエスケープする。"""
    special_chars = r'+-&|!(){}[]^"~*?:\/'
    return "".join(f"\\{c}" if c in special_chars else c for c in s)
