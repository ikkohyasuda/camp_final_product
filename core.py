# core.py
# 共通ロジック：rules.csv 読み込み / マッチ / 症状チェック / メッセージ生成

from dataclasses import dataclass
from typing import List, Dict
import csv
from pathlib import Path


@dataclass
class CategoryRule:
    category: str
    effect_name: str
    keywords: List[str]
    symptoms: List[str]


def die(msg: str) -> None:
    raise SystemExit(f"\n[ERROR] {msg}\n")


def load_rules(csv_path: str = "rules.csv") -> List[CategoryRule]:
    path = Path(csv_path)
    if not path.exists():
        die(f"{csv_path} が見つかりません。{Path.cwd()} を確認してください。")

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
    items: List[str] = []
    while True:
        line = input("> ").strip()
        if line == "":
            break
        items.append(line)
    return items


def match_rules_by_drugs(drugs: List[str], rules: List[CategoryRule]) -> List[CategoryRule]:
    hits: List[CategoryRule] = []
    for rule in rules:
        for d in drugs:
            if any(k in d for k in rule.keywords):
                hits.append(rule)
                break
    return hits


def match_rules_by_text(text: str, rules: List[CategoryRule]) -> List[CategoryRule]:
    hits: List[CategoryRule] = []
    for rule in rules:
        if any(k in text for k in rule.keywords):
            hits.append(rule)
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
    effect = rule.effect_name.strip()
    cat = rule.category.strip()
    if cat and cat in effect:
        return effect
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
        if not positives:
            continue

        matched_drugs = [d for d in drugs if any(k in d for k in r.keywords)]
        if not matched_drugs:
            matched_drugs = drugs

        drug_list = "、".join(matched_drugs)
        effect = _format_effect(r)
        cat_tag = "" if (r.category in effect) else f"（注意カテゴリ：{r.category}）"
        checked_tag = f"（お困りの症状：{'、'.join(positives)}）"

        msg = (
            f"メッセージ：{drug_list}を服用している方では、"
            f"{effect}が起こることがあります{cat_tag}{checked_tag}。"
            "気になる症状がある場合は、このメッセージを医師・薬剤師に見せてご相談ください。"
            "なお、これらの症状が薬の副作用かどうかの最終判断は医師が行います。"
        )
        messages.append(msg)

    return messages


def extract_drug_names_from_text(text: str, hits) -> list[str]:
    """
    OCR全文とヒットしたルールから、実際に出現した薬剤名を抽出する
    ※ r.keywords は list[str] 前提
    """
    found = set()

    for r in hits:
        for kw in r.keywords:
            if kw and kw in text:
                found.add(kw)

    return list(found)
