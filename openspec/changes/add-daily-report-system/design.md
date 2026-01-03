## Context

LifeTrackerは、開発者の日々の作業を自動追跡し、日報を自動生成するmacOS専用ツールである。ユーザーはOrattaで、Dropbox + Obsidianを活用したワークフローを持つ。

### Constraints

- macOS専用（Vision Framework、screencapture、AppleScriptに依存）
- プライバシー重視（画像は即削除、ログはローカル保存）
- シンプル実装優先（単一ファイルスクリプト）

## Goals / Non-Goals

### Goals

- 毎分の作業ログ自動収集
- 1日の終わりに日報自動生成
- 低ストレージ消費（画像削除、JSONLのみ保存）
- Obsidian連携可能な出力形式

### Non-Goals

- クロスプラットフォーム対応
- リアルタイムダッシュボード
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

## Risks / Trade-offs

| Risk | Mitigation |
|------|------------|
| OCR精度が低い場合がある | テキストが不完全でも日報生成可能、画像は即削除のため再OCR不可 |
| launchd停止に気づかない | `/tmp/worklog_error.log`でエラー確認、定期的な動作確認推奨 |
| Claude API障害 | `--dry-run`オプションでAPI呼び出し前にプレビュー可能 |
| macOSアップデートで動作不良 | ocrmacとscreencaptureはApple公式APIを使用、比較的安定 |

## Data Flow

```
毎分（launchd）
    │
    ▼
worklog_capture.py
    │
    ├─ 接続ディスプレイ数を検出
    ├─ 各ディスプレイをループ:
    │   ├─ screencapture -D <n> → 一時スクリーンショット
    │   ├─ ocrmac → テキスト抽出
    │   └─ 一時画像削除
    ├─ AppleScript → アクティブウィンドウ情報取得
    └─ ~/.worklog/log_YYYYMMDD.jsonl に追記（display_id付き）

1日の終わり（手動）
    │
    ▼
generate_report.py
    │
    ├─ ~/.worklog/log_YYYYMMDD.jsonl 読み込み
    ├─ 前処理:
    │   ├─ 連続する同一アプリ/ウィンドウをグループ化
    │   ├─ 重複OCRテキストを除去
    │   └─ 時間帯ごとに要約
    ├─ Claude API → 日報生成（最適化済みデータ）
    └─ ~/.worklog/report_YYYYMMDD.md 出力
```

## File Structure

```
~/scripts/worklog/
├── worklog_capture.py     # 毎分実行スクリプト
└── generate_report.py     # 日報生成スクリプト

~/.worklog/
├── log_YYYYMMDD.jsonl     # 日次作業ログ
└── report_YYYYMMDD.md     # 生成された日報

~/Library/LaunchAgents/
└── com.worklog.capture.plist  # launchd設定
```

## Open Questions

- [ ] 日報生成も自動化するか？（夜間バッチ）
- [ ] 古いログの自動削除ポリシーは？
- [ ] スクリーンロック中のキャプチャスキップは必要か？
