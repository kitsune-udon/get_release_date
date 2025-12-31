# get_release_date

MusicBrainz APIを使用して楽曲のリリース日を取得するツール。

## 概要

TSV形式で曲名とアーティスト名を受け取り、MusicBrainzから最適なリリース情報を検索して出力します。
オリジナルリリースを優先し、スコアリングアルゴリズムによって以下を除外・ペナルティ化します：

- コンピレーションアルバム
- ライブ版、リミックス版
- インストゥルメンタルなどのバリアント版
- 再発盤

## 必要要件

- Python 3.12以上
- [uv](https://github.com/astral-sh/uv) (パッケージマネージャー)

## インストール

```bash
# リポジトリをクローン
git clone <repository-url>
cd get_release_date

# 依存関係は uv が自動的に管理します
```

## 使用方法

### 基本的な使い方

```bash
# TSVファイルから読み込んで処理
uv run python main.py < input.tsv > output.tsv

# テストデータで実行
uv run python main.py < test_input.tsv > test_output.tsv
```

### 入力フォーマット

TSV形式（タブ区切り）で以下のカラムを含む必要があります：

```
Title	Artist
Shape of You	Ed Sheeran
Blinding Lights	The Weeknd
```

### 出力フォーマット

以下の7カラムのTSV形式で出力されます：

```
Title	Artist	Date	Status	Score	ReleaseTitle	Info
```

- **Title**: 入力された曲名
- **Artist**: 入力されたアーティスト名
- **Date**: リリース日（YYYY-MM-DD形式）
- **Status**: 処理結果（OK、ERROR、NO_MATCH）
- **Score**: 選択されたリリースのスコア
- **ReleaseTitle**: リリースのタイトル
- **Info**: 詳細情報（JSON形式）

## 設定

設定は [src/config.py](src/config.py) で定義されています。

### API設定（APIConfig）

- `base_url`: MusicBrainz APIのベースURL
- `user_agent`: APIリクエスト時のUser-Agent
- `timeout`: リクエストタイムアウト（秒）
- `sleep_sec`: リクエスト間隔（1.0秒、MusicBrainz推奨）
- `max_retries`: 最大リトライ回数（3回）
- `backoff_multiplier`: バックオフ倍率（3倍）
- `search_limit`: 検索結果の最大取得数（25件）
- `enable_cache`: キャッシュ有効化（True）
- `cache_dir`: キャッシュディレクトリ（.cache）
- `cache_ttl_days`: キャッシュ有効期限（30日）

### スコアリング設定

各種重み、ボーナス、ペナルティは [src/config.py](src/config.py) の以下のクラスで定義：

- `ScoringWeights`: 基本スコアの重み
- `TypeBonuses`: リリースタイプごとのボーナス
- `PrecisionBonuses`: 日付精度ボーナス
- `StatusBonuses`: リリースステータスボーナス
- `VariantDetection`: バリアント検出キーワードとペナルティ
- `SecondaryTypeFilter`: 除外するセカンダリタイプ
- `SelectionConfig`: 選択ロジックの設定

## プロジェクト構造

```
.
├── main.py                 # メインスクリプト
├── src/
│   ├── config.py          # 設定と定数
│   ├── exceptions.py      # カスタム例外
│   ├── models.py          # データモデル
│   ├── http_client.py     # HTTPクライアント（キャッシュ機能付き）
│   ├── musicbrainz.py     # MusicBrainz API呼び出し
│   ├── scoring.py         # スコアリングロジック
│   ├── resolver.py        # リリース日解決の統合
│   └── utils.py           # ユーティリティ関数
├── test_input.tsv         # テスト用入力データ
├── .cache/                # APIレスポンスキャッシュ（自動生成）
└── README.md
```

## 開発

### 型チェック

```bash
uv run mypy --strict .
```

### テスト実行

```bash
# テストデータで実行
uv run python main.py < test_input.tsv > test_output.tsv

# 結果確認
cat test_output.tsv
```

## エラーハンドリング

- **MusicBrainzAPIError**: API通信エラー、タイムアウト、接続エラー
  - 自動リトライ（最大3回、指数バックオフ）
  - タイムアウト時はセッションをリセット
- **NO_MATCH**: 候補が見つからない、またはスコアが閾値未満
- **ERROR**: その他の予期しないエラー

エラー発生時もTSV形式で出力され、Statusカラムに ERROR または NO_MATCH が記録されます。

## キャッシュ

- APIレスポンスは `.cache/` ディレクトリにJSON形式で保存
- キャッシュは30日間有効
- 破損したキャッシュは自動的に削除され、再取得される
- キャッシュは `cache_dir` 設定で無効化可能

## ライセンス

MIT License
