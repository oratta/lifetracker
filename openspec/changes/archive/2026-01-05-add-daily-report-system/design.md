## Context

LifeTrackerは、開発者の日々の作業を自動追跡し、日報を自動生成するmacOS専用ツールである。ユーザーはOrattaで、Dropbox + Obsidianを活用したワークフローを持つ。

### Constraints

- macOS専用（Vision Framework、screencapture、AppleScriptに依存）
- プライバシー重視（画像は即削除、ログはローカル保存）
- シンプル実装優先（単一ファイルスクリプト）

## Goals / Non-Goals

### Goals

- 毎分の作業ログ自動収集
- 深夜3時に日報を完全自動生成
- 生産性スコアリングによる日々の振り返り支援
- HTMLダッシュボードでリッチな可視化
- 低ストレージ消費（画像削除、JSONLのみ保存）
- 将来的なWebアプリ化への拡張性

### Non-Goals

- クロスプラットフォーム対応
- リアルタイムダッシュボード（将来のWebアプリで対応予定）
- クラウド同期
- 複数マシン統合

## Decisions

### Decision 1: macOS Vision Framework for OCR

**What**: `ocrmac`ライブラリを使用してmacOS Vision FrameworkでOCRを行う

**Why**:
- ローカル処理でプライバシー保護
- macOS標準機能で追加依存なし
- 日本語対応良好

**Alternatives considered**:
- Tesseract OCR: クロスプラットフォームだが日本語精度が低い
- Cloud OCR (Google/AWS): 高精度だがプライバシー懸念とコスト

### Decision 2: JSONL format for logs

**What**: 作業ログをJSONL（1行1JSON）形式で保存

**Why**:
- 追記が容易（ファイルロック最小）
- 各エントリが独立（破損に強い）
- 標準ツールで処理可能（jq, grep等）

**Alternatives considered**:
- SQLite: 強力だがオーバーキル
- CSV: 構造化データに不向き
- 単一JSON: ファイルロックとメモリ問題

### Decision 3: launchd for scheduling

**What**: macOS launchdで毎分実行

**Why**:
- macOS標準の推奨方法
- ログイン時自動開始
- システム再起動後も継続

**Alternatives considered**:
- cron: 非推奨（macOSでは制限あり）
- 常駐プロセス: リソース消費

### Decision 4: Immediate screenshot deletion

**What**: OCR処理後、スクリーンショット画像を即削除

**Why**:
- プライバシー保護（機密情報が画像に残らない）
- ストレージ節約
- テキストログのみで十分な情報量

### Decision 5: Multi-display individual capture

**What**: 全ディスプレイを個別にキャプチャし、それぞれOCR処理

**Why**:
- マルチディスプレイ環境で全ての作業を記録
- 各ディスプレイのコンテキストを分離して保存
- ディスプレイごとのアクティビティを追跡可能

**Alternatives considered**:
- アクティブウィンドウのみ: 最軽量だが他ディスプレイの作業が漏れる
- 全ディスプレイ結合: 1枚の巨大画像になりOCRテキストが混在

**Implementation**:
```bash
# 各ディスプレイを個別にキャプチャ
screencapture -D 1 /tmp/display1.png
screencapture -D 2 /tmp/display2.png
# ...
```

### Decision 6: Log preprocessing for API cost optimization

**What**: 日報生成前にログを前処理（重複除去・グループ化）してAPIトークン数を削減

**Why**:
- 生ログをそのまま送ると月額$15-17のAPIコスト
- 前処理により月額$1未満に削減可能
- 情報の質は維持しつつ量を削減

**Preprocessing steps**:
1. 連続する同一アプリ/ウィンドウのエントリをグループ化
2. 各グループから代表的なOCRテキストを抽出（重複排除）
3. 時間帯ごとに要約形式でまとめる

**Before**: 1,440エントリ、~180,000トークン
**After**: 20-30グループ、~10,000トークン

**Alternatives considered**:
- 全ログ送信: シンプルだがコスト高
- ローカルLLM要約: 追加のセットアップが必要

### Decision 7: Day boundary at 3 AM

**What**: 1日の区切りを深夜3時とし、ログファイル名もそれに合わせる

**Why**:
- 深夜作業が翌日扱いにならない（例: 1時まで作業→その日の日報に含まれる）
- 3時以降に作業している可能性は低い
- 朝起きたときに前日の日報が完成している

**Implementation**:
- ログファイル: `log_YYYYMMDD.jsonl` の日付は3時で切り替え
- 例: 1/4 02:30の作業 → `log_20260103.jsonl`に記録
- 例: 1/4 03:30の作業 → `log_20260104.jsonl`に記録

### Decision 8: Automatic report generation at 3 AM

**What**: launchdで深夜3時に日報を自動生成

**Why**:
- 手動実行の手間を省く
- 毎朝、前日の日報が確認可能
- 日付境界と同時刻で整合性を保つ

**Implementation**:
```xml
<!-- com.worklog.report.plist -->
<key>StartCalendarInterval</key>
<dict>
    <key>Hour</key>
    <integer>3</integer>
    <key>Minute</key>
    <integer>0</integer>
</dict>
```

### Decision 9: Phased output format (Markdown → HTML)

**What**: MVPではMarkdown出力（Obsidian連携）、Phase 2でHTMLダッシュボード追加

**Why**:
- Markdownで先に項目・内容を確認
- 手戻りを最小化してからリッチ化
- Obsidianとの連携でナレッジベースに統合
- 段階的に機能追加

**Phase 1 (MVP)**: Markdown出力
- `~/.worklog/reports/YYYYMMDD.md`
- Obsidianで閲覧・編集可能
- シンプルなテキストベース
- スコア、時間帯サマリー、AI日報テキストを含む

**Phase 2 (Enhancement)**: HTMLダッシュボード追加
- `~/.worklog/reports/YYYYMMDD.html`
- 単一HTMLファイル（CSS埋め込み）
- ビジュアルリッチな表現（カラー、グラフ等）
- レスポンシブデザイン
- Markdownと併用または置換

### Decision 10: Productivity scoring

**What**: 日々の活動を複数の指標でスコアリング

**Why**:
- 「昨日は良かった/頑張るべきだった」を一目で判断
- 長期的なトレンド把握
- モチベーション維持

**Scoring metrics** (初期案、調整可能):

| 指標 | 計算方法 | 重み |
|------|---------|------|
| 総作業時間 | ログ記録時間の合計 | 30% |
| 集中度 | 長時間同一アプリ使用率 | 25% |
| 開発時間比率 | IDE/ターミナル等の使用率 | 25% |
| タスク多様性 | ユニークアプリ/ウィンドウ数 | 10% |
| 深夜作業ペナルティ | 23時以降の作業で減点 | 10% |

**Score ranges**:
- 90-100: Excellent（素晴らしい日）
- 70-89: Good（良い日）
- 50-69: Average（普通）
- 30-49: Below Average（改善の余地あり）
- 0-29: Poor（要振り返り）

**Note**: スコアリングロジックは使いながら調整予定

## Risks / Trade-offs

| Risk | Mitigation |
|------|------------|
| OCR精度が低い場合がある | テキストが不完全でも日報生成可能、画像は即削除のため再OCR不可 |
| launchd停止に気づかない | `/tmp/worklog_error.log`でエラー確認、定期的な動作確認推奨 |
| Claude API障害 | `--dry-run`オプションでAPI呼び出し前にプレビュー可能 |
| macOSアップデートで動作不良 | ocrmacとscreencaptureはApple公式APIを使用、比較的安定 |

## Data Flow

```
毎分（launchd: com.worklog.capture）
    │
    ▼
worklog_capture.py
    │
    ├─ 現在時刻から論理日付を計算（3時区切り）
    ├─ 接続ディスプレイ数を検出
    ├─ 各ディスプレイをループ:
    │   ├─ screencapture -D <n> → 一時スクリーンショット
    │   ├─ ocrmac → テキスト抽出
    │   └─ 一時画像削除
    ├─ AppleScript → アクティブウィンドウ情報取得
    └─ ~/.worklog/log_YYYYMMDD.jsonl に追記（display_id付き）

深夜3時（launchd: com.worklog.report）
    │
    ▼
generate_report.py --auto
    │
    ├─ 前日の論理日付を計算
    ├─ ~/.worklog/log_YYYYMMDD.jsonl 読み込み
    ├─ 前処理:
    │   ├─ 連続する同一アプリ/ウィンドウをグループ化
    │   ├─ 重複OCRテキストを除去
    │   └─ 時間帯ごとに要約
    ├─ 生産性スコア計算
    ├─ Claude API → 日報生成（最適化済みデータ + スコア）
    └─ ~/.worklog/reports/YYYYMMDD.md 出力（MVP）
        └─ （Phase 2）YYYYMMDD.html も出力
```

## File Structure

```
~/scripts/worklog/
├── worklog_capture.py     # 毎分実行スクリプト
├── generate_report.py     # 日報生成スクリプト
└── templates/             # （Phase 2）
    └── dashboard.html     # HTMLテンプレート

~/.worklog/
├── log_YYYYMMDD.jsonl     # 日次作業ログ（3時区切り）
└── reports/
    ├── YYYYMMDD.md        # 日次Markdownレポート（MVP）
    └── YYYYMMDD.html      # 日次HTMLダッシュボード（Phase 2）

~/Library/LaunchAgents/
├── com.worklog.capture.plist  # キャプチャ用launchd（毎分）
└── com.worklog.report.plist   # 日報生成用launchd（深夜3時）
```

## Open Questions

- [x] ~~日報生成も自動化するか？~~ → 深夜3時に自動実行
- [ ] 古いログの自動削除ポリシーは？（例: 30日経過で削除）
- [ ] スクリーンロック中のキャプチャスキップは必要か？
- [ ] スコアリングの重みは実際の使用感で調整が必要
