# ocr_utils.py
from PIL import Image, ImageOps
import pytesseract


def extract_text_from_image(image_path: str) -> str:
    """
    画像から文字列を抽出（日本語: 横書き + 縦書き どちらも試す）。
    1) Exif向き補正
    2) グレースケール
    3) 自動コントラスト
    4) 2倍拡大
    5) OCR設定(psm/oem)付きで、横書き/縦書きを両方試して「長い方」を採用
    """
    img = Image.open(image_path)

    # ① 向き補正
    img = ImageOps.exif_transpose(img)

    # ② グレースケール化
    img = img.convert("L")

    # ③ コントラスト調整
    img = ImageOps.autocontrast(img)

    # ④ 2倍拡大（小さい文字対策）
    img = img.resize((img.width * 2, img.height * 2))

    # ⑤ OCR設定：レイアウトをある程度考慮
    config = "--oem 1 --psm 6"

    # 横書き・縦書きを両方試す
    text_h = pytesseract.image_to_string(img, lang="jpn+eng", config=config)
    text_v = pytesseract.image_to_string(img, lang="jpn_vert+eng", config=config)

    # シンプルに「文字数が多い方」を採用（まずはMVP）
    return text_v if len(text_v) > len(text_h) else text_h
