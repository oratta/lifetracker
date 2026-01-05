# 提案: 画面収録キャプチャを常駐型デーモンアプリへ移行

## 概要

macOS TCC（Transparency, Consent, and Control）のセキュリティ制限により、launchdからの定期実行では画面収録権限が適用されない問題を解決するため、アーキテクチャを「定期実行型」から「常駐型デーモン + ログイン項目」へ移行する。

## 背景・問題

### 現状
- `worklog_capture.py` を毎分 launchd で起動し、スクリーンショットをキャプチャ・OCR処理
- PyInstallerで `.app` 化し、画面収録権限を付与済み

### 問題
**launchd経由ではいかなる方法でも画面収録が失敗する**

試行済みの方法（すべて失敗）:
1. launchd + Python直接実行
2. launchd + アプリ実行ファイル直接呼び出し
3. launchd + `open -a` コマンド
4. launchd + `open -a -n` （新規インスタンス）
5. launchd + `LimitLoadToSessionType: Aqua`
6. launchd + osascript経由
7. py2app（ビルド自体が失敗）
8. osacompile でAppleScriptアプリ作成

### 動作確認済み
- ターミナルから直接実行 → ✅ 成功
- Finderからダブルクリック → ✅ 成功

### 根本原因
macOS TCCは、画面収録のような高度なプライバシー権限を：
- **ユーザーの直接操作で起動されたプロセス** にのみ適用
- **launchdから起動されたプロセス** には適用しない（セキュリティ設計上の仕様）

## 提案する解決策

### アーキテクチャ変更

**変更前（定期実行型）:**
```
launchd (毎分) → WorklogCapture.app → 終了
```

**変更後（常駐型）:**
```
ログイン項目 → WorklogCapture.app (常駐) → 60秒ごとにキャプチャ → スリープ → ループ
```

### メリット
1. **TCC権限が維持される**: ユーザーのログイン時に起動されるため、画面収録権限が正しく適用
2. **macOSの作法に準拠**: RescueTime, Timing等の時間追跡アプリと同じアーキテクチャ
3. **安定性向上**: プロセス起動/終了のオーバーヘッドが削減
4. **将来のOS更新に強い**: macOSのセキュリティ強化に対応しやすい

### 注意点
- macOS Sequoiaでは画面収録権限に定期的なリマインダーが表示される（OS仕様）
- アプリクラッシュ時の自動再起動が必要

## スコープ

### 含まれるもの
- worklog_capture.py のデーモンモード追加
- PyInstallerでの再ビルド
- ログイン項目への登録手順
- 既存launchd設定の削除

### 含まれないもの
- generate_report.py の変更（launchdで動作可能、画面収録不要）
- HTMLダッシュボード（Phase 2）

## 成功基準

1. ログイン後、WorklogCapture.app が自動起動する
2. 60秒ごとにスクリーンショットキャプチャが実行される
3. ログファイル（JSONL）が正常に書き込まれる
4. 画面収録権限ダイアログが繰り返し表示されない
