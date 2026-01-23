# Medication Safety Check (CLI) - CSV rules (v3)

## What this is
Python初心者向けのCLIアプリです。
- 診断しません
- 中止/変更を勧めません
- 症状を整理し、医師・薬剤師に相談するための「メモ」を作ります

## Files
- cli_app.py : 実行ファイル
- rules.csv  : ルール（編集するのは基本ここだけ）

## Run
```bash
python3 cli_app.py
```

## v3 changes
- 「症状チェックで y が1つでもあったカテゴリ」だけ、相談用メッセージを出します
- メッセージ内のカテゴリ表記の重複を避けます（例：出血（あざ・鼻血など）（出血）にならない）

## v4 change
- 相談用メッセージに、チェックで y になった症状を追記します（例：チェック：鼻血、あざが増えた）
