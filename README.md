# Medication Safety Check (CLI) - manual input & OCR (shared rules.csv)

このフォルダには「手入力版」と「OCR版」の2つのCLIを入れています。
どちらも同じ `rules.csv` を参照します（編集は rules.csv だけでOK）。

## Files
- cli_manual.py : 薬剤名を手入力する版
- cli_ocr.py    : 画像をOCRして文字列から薬剤名キーワードを拾う版（まずは全文部分一致）
- core.py       : 共通ロジック（rules.csvの読み込み、症状チェック、メッセージ生成）
- ocr_utils.py  : OCR処理（Tesseract + pytesseract）
- rules.csv     : ルールデータ（共通）
- requirements_ocr.txt : OCR版で追加インストールが必要なもの

## Run (manual)
```bash
python3 cli_manual.py
```

## Run (OCR)
OCR版は追加インストールが必要です。

1) MacにTesseract（Homebrew）
```bash
brew install tesseract
# 日本語が入っているか確認
tesseract --list-langs
```

2) Pythonライブラリ
```bash
pip install -r requirements_ocr.txt
```

3) 実行
```bash
python3 cli_ocr.py
```

## How OCR matching works (MVP)
- OCRで抽出した全文テキストを使い、rules.csvのkeywordsを「部分一致」で照合します。
- 次の段階で「薬名っぽい行だけ抽出」に改善できます。
