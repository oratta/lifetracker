#!/usr/bin/env python3
"""
TCC権限検証: rumpsメニューバーアプリから画面収録が動作するか確認
結果は /tmp/tcc_test_results.txt に出力されます
"""

import rumps
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

RESULT_FILE = "/tmp/tcc_test_results.txt"

def log(msg):
    """結果をファイルに書き出し"""
    with open(RESULT_FILE, "a") as f:
        f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
    print(msg)


class TCCTestApp(rumps.App):
    def __init__(self):
        super().__init__("TCC Test", title="🧪")
        # 結果ファイルをクリア
        with open(RESULT_FILE, "w") as f:
            f.write("=== TCC権限検証 ===\n")

    @rumps.clicked("1. スクリーンショットテスト")
    def test_screenshot(self, _):
        log("スクリーンショットテスト実行中...")
        try:
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp_path = tmp.name

            result = subprocess.run(
                ["screencapture", "-x", "-D", "1", tmp_path],
                capture_output=True,
                timeout=10
            )

            if Path(tmp_path).exists():
                size = Path(tmp_path).stat().st_size
                Path(tmp_path).unlink()
                if size > 1000:
                    log(f"✅ スクリーンショット成功: {size:,} bytes")
                else:
                    log(f"⚠️ 警告: ファイルが小さい ({size} bytes)")
            else:
                log("❌ 失敗: ファイル未作成")
        except Exception as e:
            log(f"❌ エラー: {e}")

    @rumps.clicked("2. OCRテスト")
    def test_ocr(self, _):
        log("OCRテスト実行中...")
        try:
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp_path = tmp.name

            subprocess.run(["screencapture", "-x", "-D", "1", tmp_path], capture_output=True, timeout=10)

            if not Path(tmp_path).exists() or Path(tmp_path).stat().st_size < 1000:
                log("❌ スクショ取得失敗")
                return

            from ocrmac import ocrmac
            ocr_result = ocrmac.OCR(tmp_path).recognize()
            text = " ".join([item[0] for item in ocr_result]) if ocr_result else ""
            Path(tmp_path).unlink()

            if text:
                log(f"✅ OCR成功: {len(text)}文字検出")
            else:
                log("⚠️ テキスト検出なし")
        except Exception as e:
            log(f"❌ OCRエラー: {e}")

    @rumps.clicked("3. 全ディスプレイテスト")
    def test_all_displays(self, _):
        log("全ディスプレイテスト実行中...")
        try:
            import json
            result = subprocess.run(
                ["system_profiler", "SPDisplaysDataType", "-json"],
                capture_output=True, timeout=10
            )
            data = json.loads(result.stdout)
            displays = []
            for gpu in data.get("SPDisplaysDataType", []):
                displays.extend(gpu.get("spdisplays_ndrvs", []))
            display_count = len(displays) if displays else 1

            success = 0
            for i in range(1, display_count + 1):
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                    tmp_path = tmp.name
                subprocess.run(["screencapture", "-x", "-D", str(i), tmp_path], capture_output=True, timeout=10)
                if Path(tmp_path).exists() and Path(tmp_path).stat().st_size > 1000:
                    success += 1
                    log(f"  Display {i}: ✅")
                    Path(tmp_path).unlink()
                else:
                    log(f"  Display {i}: ❌")
            log(f"結果: {success}/{display_count} 成功")
        except Exception as e:
            log(f"❌ エラー: {e}")

    @rumps.clicked("終了")
    def quit_app(self, _):
        print("\n終了します")
        rumps.quit_application()


if __name__ == "__main__":
    print("=" * 50)
    print("TCC権限検証アプリ起動")
    print("メニューバーの🧪をクリックしてテスト実行")
    print("結果はこのターミナルに表示されます")
    print("=" * 50)
    TCCTestApp().run()
