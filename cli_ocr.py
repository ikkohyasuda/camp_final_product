# cli_ocr.py
# OCR版（rules.csv共通）
# 改善1: OCRを複数パターン試し、rules.csvのkeywordsに最もヒットする結果を採用する

from PIL import Image, ImageOps
import pytesseract

from core import load_rules, match_rules_by_text, ask_symptoms, build_messages_grouped


def ocr_candidates(image_path: str) -> list[str]:
    """
    画像を前処理した上で、複数のOCR設定（lang/psm）で文字列候補を作る。
    """
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img)
    img = img.convert("L")
    img = ImageOps.autocontrast(img)
    img = img.point(lambda x: 0 if x < 160 else 255, "1")
    img = img.resize((img.width * 2, img.height * 2))

    candidates: list[str] = []
    for lang in ["jpn+eng", "jpn_vert+eng"]:
        for psm in [6, 11, 4]:  # 6:ブロック, 11:疎なテキスト, 4:段組み想定
            config = f"--oem 1 --psm {psm}"
            text = pytesseract.image_to_string(img, lang=lang, config=config)
            candidates.append(text)

    return candidates


def choose_best_text(texts: list[str], rules) -> tuple[str, list]:
    """
    OCR結果の候補の中から、rules.csvのkeywordsに最もヒットするものを選ぶ。
    """
    best_text = ""
    best_hits = []
    best_score = -1

    for t in texts:
        hits = match_rules_by_text(t, rules)
        score = len(hits)
        if score > best_score:
            best_score = score
            best_text = t
            best_hits = hits

    return best_text, best_hits


def main() -> None:
    print("===================================")
    print(" お薬の安全チェック（CLI / OCR版）")
    print("===================================")
    print("※このツールは診断や処方変更を行いません。")
    print("　症状を整理し、相談のきっかけを作るためのものです。\n")

    rules = load_rules("rules.csv")

    # 入力のクォート（' "）を除去して安全にする
    image_path = input("1) お薬手帳の画像ファイルパスを入力してください: ").strip().strip("'").strip('"')
    if not image_path:
        print("画像パスが入力されていません。終了します。")
        return

    # OCRを複数パターン試してベストを採用
    texts = ocr_candidates(image_path)
    text, hits = choose_best_text(texts, rules)

    # OCR全文を保存（デバッグしやすい）
    with open("ocr_output.txt", "w", encoding="utf-8") as f:
        f.write(text)
    print("OCR全文を ocr_output.txt に保存しました。")

    print("\n--- OCR結果（確認用：一部） ---")
    preview = text.replace("\n", " ")
    print(preview[:300] + ("..." if len(preview) > 300 else ""))
    print("-----------------------------\n")

    if not hits:
        print("注意カテゴリに該当しそうな薬剤キーワードは見つかりませんでした。")
        print("（写真の画質が原因のことがあります。拡大・明るさ・正面撮りを試してください）")
        return

    print("2) 該当する可能性のある注意カテゴリ")
    for r in hits:
        print(f"- {r.category}")

    symptom_results = {}
    for r in hits:
        symptom_results[r.category] = ask_symptoms(r)

    from core import extract_drug_names_from_text

    drug_names = extract_drug_names_from_text(text, hits)

    if not drug_names:
        drug_names = ["画像から読み取ったお薬（OCR）"]

    messages = build_messages_grouped(drug_names, hits, symptom_results)

    print("\n===================================")
    print(" 相談用メッセージ（症状が y のカテゴリのみ）")
    print("===================================")

    if not messages:
        print("症状チェックで『y』が選ばれたカテゴリはありませんでした。")
        print("気になる症状があれば、医師・薬剤師にご相談ください。")
        return

    for m in messages:
        print("-" * 60)
        print(m)


if __name__ == "__main__":
    main()
