#!/usr/bin/env python3
"""
MusicBrainz APIを使用して楽曲のリリース日を取得するツール。

TSV形式で曲名とアーティスト名を受け取り、リリース日を検索して出力する。
オリジナルリリースを優先し、再発盤やベスト盤などは除外する。
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from typing import TextIO

from src.exceptions import MusicBrainzAPIError
from src.models import Result
from src.resolver import resolve_release_date


def serialize_info(result: Result) -> str:
    """
    Result の info を JSON 文字列にシリアライズする。

    Args:
        result: リリース日解決の結果

    Returns:
        JSON文字列、またはエラー時はエラー情報を含むJSON
    """
    if not result.info:
        return "null"

    try:
        return json.dumps(asdict(result.info), ensure_ascii=False)
    except (TypeError, ValueError) as e:
        return f'{{"error": "JSON serialization failed: {e}"}}'


def format_tsv_output(
    title: str,
    artist: str,
    date: str = "",
    status: str = "",
    mb_title: str = "",
    mb_artist: str = "",
    info: str = "null",
) -> str:
    """
    TSV形式の出力行を生成する。

    Args:
        title: 曲名
        artist: アーティスト名
        date: リリース日
        status: ステータス (OK/NO_MATCH/ERROR)
        mb_title: MusicBrainzの曲名
        mb_artist: MusicBrainzのアーティスト名
        info: JSON形式の詳細情報

    Returns:
        TSV形式の文字列
    """
    return f"{title}\t{artist}\t{date}\t{status}\t{mb_title}\t{mb_artist}\t{info}"


def process_line(line: str, output: TextIO, error_output: TextIO) -> None:
    """
    1行の入力を処理してリリース日を検索・出力する。

    Args:
        line: 入力行 (TSV形式: title \t artist)
        output: 正常出力先
        error_output: エラー出力先
    """
    line = line.rstrip("\n")
    if not line.strip():
        return

    cols = line.split("\t")
    if len(cols) < 2:
        print(
            f"Invalid input format (expected 2+ columns): {line}",
            file=error_output,
        )
        return

    title, artist = cols[0].strip(), cols[1].strip()
    if not title or not artist:
        print(f"Empty title or artist: {line}", file=error_output)
        return

    try:
        result = resolve_release_date(title, artist)
        info_str = serialize_info(result)

        if info_str.startswith('{"error"'):
            print(f"Warning: Failed to serialize info for {title}", file=error_output)

        output_line = format_tsv_output(
            title=title,
            artist=artist,
            date=result.release_date,
            status=result.status,
            mb_title=result.mb_title,
            mb_artist=result.mb_artist,
            info=info_str,
        )
        print(output_line, file=output)

    except MusicBrainzAPIError as e:
        status_code = f" (HTTP {e.status_code})" if e.status_code else ""
        error_msg = f"API error{status_code}: {e}"
        print(
            format_tsv_output(title, artist, "", "ERROR", "", "", error_msg),
            file=error_output,
        )
        print(
            format_tsv_output(title, artist, "", "ERROR", "", "", "null"), file=output
        )

    except Exception as e:
        error_msg = f"Unexpected error: {type(e).__name__}: {e}"
        print(
            format_tsv_output(title, artist, "", "ERROR", "", "", error_msg),
            file=error_output,
        )
        print(
            format_tsv_output(title, artist, "", "ERROR", "", "", "null"), file=output
        )


def main() -> None:
    """
    標準入力からTSV（タブ区切り）を読み込み、リリース日を検索して出力する。

    入力形式: title \t artist
    出力形式: title \t artist \t date \t status \t mb_title \t mb_artist \t info_json

    エラー時もTSV形式を維持し、statusカラムに"ERROR"を設定する。
    エラーメッセージはstderrに出力される。
    """
    try:
        for line in sys.stdin:
            process_line(line, sys.stdout, sys.stderr)
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        sys.exit(130)  # SIGINT の終了コード


if __name__ == "__main__":
    main()
