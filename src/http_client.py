"""HTTPクライアントの管理。"""

from __future__ import annotations

import hashlib
import json
import ssl
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

from .config import API
from .exceptions import MusicBrainzAPIError

_session: Optional[requests.Session] = None


def _get_cache_path(url: str, params: dict[str, Any]) -> Path:
    """キャッシュファイルのパスを生成する。"""
    # URLとパラメータからハッシュを生成
    cache_key = f"{url}?{json.dumps(params, sort_keys=True)}"
    key_hash = hashlib.sha256(cache_key.encode()).hexdigest()[:16]

    cache_dir = Path(API.cache_dir)
    cache_dir.mkdir(exist_ok=True)
    return cache_dir / f"{key_hash}.json"


def _load_from_cache(cache_path: Path) -> Optional[dict[str, Any]]:
    """キャッシュからデータを読み込む。"""
    if not cache_path.exists():
        return None

    try:
        with open(cache_path, "r", encoding="utf-8") as f:
            cache_data = json.load(f)

        # TTLチェック
        cached_at = datetime.fromisoformat(cache_data["cached_at"])
        ttl = timedelta(days=API.cache_ttl_days)

        if datetime.now() - cached_at > ttl:
            # 期限切れ
            cache_path.unlink(missing_ok=True)
            return None

        result: dict[str, Any] = cache_data["data"]
        return result
    except (json.JSONDecodeError, KeyError, ValueError):
        # 破損したキャッシュを削除
        cache_path.unlink(missing_ok=True)
        return None


def _save_to_cache(cache_path: Path, data: dict[str, Any]) -> None:
    """データをキャッシュに保存する。"""
    cache_data = {
        "cached_at": datetime.now().isoformat(),
        "data": data,
    }

    try:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
    except (OSError, TypeError):
        # キャッシュ保存失敗は無視（致命的ではない）
        pass


class TLSAdapter(HTTPAdapter):
    """カスタムTLS設定を持つHTTPAdapter。"""

    def init_poolmanager(self, *args: Any, **kwargs: Any) -> Any:
        ctx = create_urllib3_context()
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.maximum_version = ssl.TLSVersion.TLSv1_3
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)  # type: ignore[no-untyped-call]


def get_session() -> requests.Session:
    """グローバルHTTPセッションを取得または作成する。"""
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update({"User-Agent": API.user_agent})
        adapter = TLSAdapter(pool_connections=1, pool_maxsize=1, max_retries=0)
        _session.mount("https://", adapter)
        _session.mount("http://", adapter)
    return _session


def reset_session() -> None:
    """グローバルセッションをリセットする（接続エラー後のバックオフ対策）。"""
    global _session
    if _session is not None:
        _session.close()
        _session = None


def mb_get(path: str, params: dict[str, Any]) -> dict[str, Any]:
    """
    MusicBrainz APIにGETリクエストを送信する。

    キャッシュが有効な場合、以前の結果を返す。

    Raises:
        MusicBrainzAPIError: APIエラー、接続エラー、タイムアウト等
    """
    url = f"{API.base_url}{path}"

    # キャッシュチェック
    if API.enable_cache:
        cache_path = _get_cache_path(url, params)
        cached_data = _load_from_cache(cache_path)
        if cached_data is not None:
            return cached_data

    # キャッシュがない場合はAPIリクエスト
    session = get_session()

    for attempt in range(API.max_retries):
        try:
            response = session.get(url, params=params, timeout=API.timeout, verify=True)
            response.raise_for_status()
            time.sleep(API.sleep_sec)
            data: dict[str, Any] = response.json()

            # キャッシュに保存
            if API.enable_cache:
                _save_to_cache(cache_path, data)

            return data

        except requests.exceptions.Timeout as e:
            # タイムアウト
            if attempt < API.max_retries - 1:
                time.sleep(API.backoff_multiplier * (attempt + 1))
                continue
            raise MusicBrainzAPIError(
                f"Request timeout after {API.max_retries} attempts: {e}"
            ) from e

        except (requests.exceptions.SSLError, requests.exceptions.ConnectionError) as e:
            # 接続エラー
            reset_session()
            session = get_session()
            if attempt < API.max_retries - 1:
                time.sleep(API.backoff_multiplier * (attempt + 1))
                continue
            raise MusicBrainzAPIError(
                f"Connection failed after {API.max_retries} attempts: {e}"
            ) from e

        except requests.exceptions.HTTPError as e:
            # HTTPエラー
            status_code = e.response.status_code if e.response else None
            raise MusicBrainzAPIError(
                f"HTTP error: {e}", status_code=status_code
            ) from e

        except requests.exceptions.RequestException as e:
            # その他のリクエストエラー
            raise MusicBrainzAPIError(f"Request failed: {e}") from e

    # この行には到達しない（ループ内で必ずreturnかraiseされる）
    raise AssertionError("Unreachable code in mb_get")
