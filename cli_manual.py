# cli_app.py
# お薬の安全チェック（CLI / CSVルール読込版）
# 方針：診断しない・中止/変更を促さない・相談用メモを作る

from dataclasses import dataclass
from typing import List, Dict
import csv
from pathlib import Path


@dataclass
class CategoryRule:
    category: str
    effect_name: str
    keywords: List[str]  # 部分一致のキーワード
    symptoms: List[str]  # y/nで確認する項目


RULES_CSV = "rules.csv"  # 同じフォルダに置く想定


def die(msg: str) -> None:
    """初心者向け：わかりやすく終了する"""
    raise SystemExit(f"\n[ERROR] {msg}\n")


def load_rules(csv_path: str) -> List[CategoryRule]:
    path = Path(csv_path)
    if not path.exists():
        die(f"{csv_path} が見つかりません。cli_app.py と同じフォルダに置いてください。")

    rules: List[CategoryRule] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"category", "effect_name", "keywords", "symptoms"}
        if reader.fieldnames is None:
            die("CSVのヘッダーが読めません。1行目に列名を書いてください。")
        missing = required - set(reader.fieldnames)
        if missing:
            die(f"rules.csv の列が足りません: {', '.join(sorted(missing))}")

        for i, row in enumerate(reader, start=2):
            category = (row.get("category") or "").strip()
            effect_name = (row.get("effect_name") or "").strip()
            keywords_raw = (row.get("keywords") or "").strip()
            symptoms_raw = (row.get("symptoms") or "").strip()

            if not category or not effect_name or not keywords_raw or not symptoms_raw:
                die(
                    f"rules.csv の {i}行目に空欄があります。category/effect_name/keywords/symptoms を確認してください。"
                )

            keywords = [k.strip() for k in keywords_raw.split("|") if k.strip()]
            symptoms = [s.strip() for s in symptoms_raw.split("|") if s.strip()]

            if not keywords:
                die(f"rules.csv の {i}行目: keywords が空です。")
            if not symptoms:
                die(f"rules.csv の {i}行目: symptoms が空です。")

            rules.append(
                CategoryRule(category=category, effect_name=effect_name, keywords=keywords, symptoms=symptoms)
            )

    return rules


def input_multiline(prompt: str) -> List[str]:
    print(prompt)
    print("（複数ある場合は改行で入力。空行で終了）")
    drugs: List[str] = []
    while True:
        line = input("> ").strip()
        if line == "":
            break
        drugs.append(line)
    return drugs


def match_rules(drugs: List[str], rules: List[CategoryRule]) -> List[CategoryRule]:
    hits: List[CategoryRule] = []
    for rule in rules:
        for d in drugs:
            if any(k in d for k in rule.keywords):
                hits.append(rule)
                break
    return hits


def ask_symptoms(rule: CategoryRule) -> Dict[str, bool]:
    print(f"\n【{rule.category}】症状チェック（y / n）")
    answers: Dict[str, bool] = {}
    for s in rule.symptoms:
        while True:
            ans = input(f"- {s} はありますか？ (y/n): ").strip().lower()
            if ans in ("y", "n"):
                answers[s] = ans == "y"
                break
            print("y か n で入力してください。")
    return answers


def _format_effect(rule: CategoryRule) -> str:
    """
    effect_name の中に category が含まれている場合は重複しやすいので、
    追加のカテゴリ表記を省くための判定用。
    """
    effect = rule.effect_name.strip()
    cat = rule.category.strip()
    # 例：category="出血", effect_name="出血（あざ・鼻血など）" → すでに含まれる
    if cat and cat in effect:
        return effect  # 追加タグなしで十分
    return effect


def build_messages_grouped(
    drugs: List[str],
    rules: List[CategoryRule],
    symptom_results: Dict[str, Dict[str, bool]],
) -> List[str]:
    """
    カテゴリごとにメッセージを1回だけ出す。
    そのカテゴリに該当した薬剤名をまとめて表示する。
    さらに「症状チェックで y が1つでもあったカテゴリ」だけ出力する。
    """
    messages: List[str] = []

    for r in rules:
        ans = symptom_results.get(r.category, {})
        positives = [sym for sym, ok in ans.items() if ok]

        # 症状チェックで y が一つもなければスキップ
        if not positives:
            continue

        matched_drugs = [d for d in drugs if any(k in d for k in r.keywords)]
        if not matched_drugs:
            continue

        drug_list = "、".join(matched_drugs)
        effect = _format_effect(r)

        # effect_name にカテゴリ名が含まれない場合だけ補足（重複回避）
        cat_tag = "" if (r.category in effect) else f"（注意カテゴリ：{r.category}）"

        # y になった症状を一言で添える（コミュニケーション補助）
        checked_tag = f"（チェック：{'、'.join(positives)}）" if positives else ""

        msg = (
            f"メッセージ：{drug_list}を服用している方では、"
            f"{effect}が起こることがあります{cat_tag}{checked_tag}。"
            "気になる症状がある場合は、このメッセージを医師・薬剤師に見せてご相談ください。"
            "なお、症状が薬の副作用かどうかの最終判断は医師が行います。"
        )
        messages.append(msg)

    return messages


def main() -> None:
    print("===================================")
    print(" お薬の安全チェック（CLI / CSV版）")
    print("===================================")
    print("※このツールは診断や処方変更を行いません。")
    print("　症状を整理し、相談のきっかけを作るためのものです。\n")

    rules = load_rules(RULES_CSV)

    drugs = input_multiline("1) 現在服用しているお薬を入力してください")
    if not drugs:
        print("お薬が入力されていません。終了します。")
        return

    hits = match_rules(drugs, rules)

    if not hits:
        print("\n注意カテゴリに該当しそうなお薬は見つかりませんでした。")
        print("気になる症状があれば、医師・薬剤師にご相談ください。")
        return

    print("\n2) 該当する可能性のある注意カテゴリ")
    for r in hits:
        print(f"- {r.category}")

    # カテゴリごとの症状チェック結果を保存
    symptom_results: Dict[str, Dict[str, bool]] = {}
    for r in hits:
        symptom_results[r.category] = ask_symptoms(r)

    print("\n===================================")
    print(" 相談用メッセージ（症状が y のカテゴリのみ）")
    print("===================================")

    messages = build_messages_grouped(drugs, hits, symptom_results)
    if not messages:
        print("症状チェックで『y』が選ばれたカテゴリはありませんでした。")
        print("気になる症状があれば、医師・薬剤師にご相談ください。")
        return

    for m in messages:
        print("-" * 60)
        print(m)


if __name__ == "__main__":
    main()
