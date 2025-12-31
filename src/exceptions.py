"""カスタム例外クラスの定義。"""

from __future__ import annotations


class MusicBrainzError(Exception):
    """MusicBrainz関連のエラーの基底クラス。"""

    pass


class MusicBrainzAPIError(MusicBrainzError):
    """MusicBrainz APIとの通信エラー。"""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        """
        Args:
            message: エラーメッセージ
            status_code: HTTPステータスコード
        """
        self.status_code = status_code
        super().__init__(message)
