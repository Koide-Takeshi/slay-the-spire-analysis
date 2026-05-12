"""Step 3: Rare card analysis for THE_SILENT.

This script focuses on rare Silent cards because rare cards are closer to the
kind of "special reward" a card-game business may care about.

Important limitation:
The public run data does not include a card rarity column, so this script uses a
small manual list of Silent rare cards.
"""

from __future__ import annotations

import gzip
import json
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "2020-09-28-18-48#1193.json.gz"
OUTPUT_DIR = ROOT / "output"
REPORT_PATH = OUTPUT_DIR / "03_rare_card_analysis.md"
CSV_PATH = OUTPUT_DIR / "03_silent_rare_card_summary.csv"
GRAPH_PATH = OUTPUT_DIR / "03_rare_card_pick_rate.png"
JP_FONT_PATHS = [
    Path("C:/Windows/Fonts/NotoSansJP-VF.ttf"),
    Path("C:/Windows/Fonts/meiryo.ttc"),
    Path("C:/Windows/Fonts/BIZ-UDGothicR.ttc"),
]


# Data names are not always the same as in-game display names.
SILENT_RARE_CARD_NAMES = {
    "Adrenaline": {"jp": "アドレナリン", "en": "Adrenaline"},
    "After Image": {"jp": "残像", "en": "After Image"},
    "Alchemize": {"jp": "錬金術", "en": "Alchemize"},
    "Bullet Time": {"jp": "バレットタイム", "en": "Bullet Time"},
    "Burst": {"jp": "バースト", "en": "Burst"},
    "Corpse Explosion": {"jp": "死体爆破", "en": "Corpse Explosion"},
    "Die Die Die": {"jp": "ダイ、ダイ、ダイ！", "en": "Die Die Die"},
    "Doppelganger": {"jp": "ドッペルゲンガー", "en": "Doppelganger"},
    "Envenom": {"jp": "猛毒の仕込み", "en": "Envenom"},
    "Glass Knife": {"jp": "ガラスのナイフ", "en": "Glass Knife"},
    "Grand Finale": {"jp": "グランドフィナーレ", "en": "Grand Finale"},
    "Malaise": {"jp": "不快感", "en": "Malaise"},
    "Night Terror": {"jp": "悪夢", "en": "Nightmare"},
    "Phantasmal Killer": {"jp": "幻影の暗殺者", "en": "Phantasmal Killer"},
    "Storm of Steel": {"jp": "鋼の嵐", "en": "Storm of Steel"},
    "A Thousand Cuts": {"jp": "メッタ切り", "en": "A Thousand Cuts"},
    "Tools of the Trade": {"jp": "商売道具", "en": "Tools of the Trade"},
    "Unload": {"jp": "アンロード", "en": "Unload"},
    "Wraith Form v2": {"jp": "死霊化", "en": "Wraith Form"},
}

SILENT_RARE_CARDS = set(SILENT_RARE_CARD_NAMES)


STARTER_AND_CURSE_CARDS = {
    "AscendersBane",
    "Strike_G",
    "Defend_G",
    "Survivor",
    "Neutralize",
}


def load_runs() -> list[dict]:
    with gzip.open(DATA_PATH, "rt", encoding="utf-8") as f:
        raw = json.load(f)
    return [record["event"] for record in raw]


def base_card(card_name: str) -> str:
    """Remove upgrade suffixes such as +1."""
    return card_name.replace("+1", "").strip()


def is_normal_silent_run(run: dict) -> bool:
    return (
        run.get("character_chosen") == "THE_SILENT"
        and run.get("is_daily") == False
        and run.get("is_trial") == False
        and run.get("chose_seed") == False
        and run.get("floor_reached", 0) > 0
    )


def dataframe_to_markdown(df: pd.DataFrame) -> str:
    display_df = df.copy()
    for column in display_df.columns:
        if pd.api.types.is_float_dtype(display_df[column]):
            display_df[column] = display_df[column].map(lambda x: f"{x:.2f}")

    headers = [str(column) for column in display_df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in display_df.iterrows():
        lines.append("| " + " | ".join(str(value) for value in row.tolist()) + " |")
    return "\n".join(lines)


def setup_japanese_font() -> None:
    for font_path in JP_FONT_PATHS:
        if font_path.exists():
            fm.fontManager.addfont(str(font_path))
            font_name = fm.FontProperties(fname=str(font_path)).get_name()
            plt.rcParams["font.family"] = font_name
            return


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    setup_japanese_font()

    runs = load_runs()
    silent_runs = [run for run in runs if is_normal_silent_run(run)]

    deck_metrics = defaultdict(list)
    offered_counts = defaultdict(int)
    picked_counts = defaultdict(int)

    for run in silent_runs:
        rare_cards_in_deck = {
            base_card(card)
            for card in run.get("master_deck", [])
            if base_card(card) in SILENT_RARE_CARDS
            and base_card(card) not in STARTER_AND_CURSE_CARDS
        }

        for card in rare_cards_in_deck:
            deck_metrics[card].append(
                {
                    "floor_reached": run.get("floor_reached"),
                    "victory": run.get("victory"),
                    "playtime_min": run.get("playtime", 0) / 60,
                    "ascension_level": run.get("ascension_level"),
                }
            )

        for choice in run.get("card_choices", []):
            picked = base_card(choice.get("picked", ""))
            not_picked = [base_card(card) for card in choice.get("not_picked", [])]
            offered = [picked] + not_picked

            for card in offered:
                if card in SILENT_RARE_CARDS:
                    offered_counts[card] += 1

            if picked in SILENT_RARE_CARDS:
                picked_counts[picked] += 1

    rows = []
    for card in sorted(SILENT_RARE_CARDS):
        card_df = pd.DataFrame(deck_metrics.get(card, []))
        deck_runs = len(card_df)
        offered = offered_counts[card]
        picked = picked_counts[card]

        rows.append(
            {
                "カード名": SILENT_RARE_CARD_NAMES[card]["jp"],
                "英語カード名": SILENT_RARE_CARD_NAMES[card]["en"],
                "デッキ採用ラン数": deck_runs,
                "平均到達階層": card_df["floor_reached"].mean() if deck_runs else None,
                "中央到達階層": card_df["floor_reached"].median() if deck_runs else None,
                "勝率": card_df["victory"].mean() if deck_runs else None,
                "平均プレイ時間_分": card_df["playtime_min"].mean() if deck_runs else None,
                "平均アセンション": card_df["ascension_level"].mean() if deck_runs else None,
                "報酬提示回数": offered,
                "報酬ピック回数": picked,
                "提示時採用率": picked / offered if offered else None,
            }
        )

    summary = pd.DataFrame(rows)
    summary = summary.sort_values(
        ["報酬ピック回数", "デッキ採用ラン数", "平均到達階層"],
        ascending=[False, False, False],
    ).reset_index(drop=True)
    summary.to_csv(CSV_PATH, index=False)

    plot_df = summary[summary["報酬提示回数"] >= 5].copy()
    plot_df = plot_df.sort_values("提示時採用率", ascending=True)

    plt.figure(figsize=(9, 6))
    plt.barh(plot_df["カード名"], plot_df["提示時採用率"], color="#4C78A8")
    plt.title("Rare Silent Cards: Pick Rate When Offered")
    plt.xlabel("Pick rate when offered")
    plt.ylabel("Rare card")
    plt.xlim(0, 1)
    plt.tight_layout()
    plt.savefig(GRAPH_PATH, dpi=160)
    plt.close()

    reliable = summary[summary["デッキ採用ラン数"] >= 5].copy()

    report = []
    report.append("# Step 3: Silent のレアカードを見る\n")
    report.append("## 目的\n")
    report.append(
        "このステップでは、THE_SILENT のレアカードだけに絞って分析します。"
        "レアカードは、カードゲームにおける特別な出会いや報酬に近く、プレイヤーが"
        "「手に入れてうれしい」と感じるかを考えるうえで重要そうだからです。\n"
    )

    report.append("## なぜレアカードに絞るのか\n")
    report.append(
        "- 初期カードやよくあるカードは、多くのランに自然に入るため、楽しさの手がかりとしてはノイズになりやすいです。"
    )
    report.append(
        "- レアカードは出会う機会が少ないぶん、提示されたときに選ばれるかどうかが、プレイヤーの期待感や魅力の手がかりになります。"
    )
    report.append(
        "- ゲーム設計の視点では、レアカードがプレイヤーにとって魅力的な体験になっているかを知ることには意味があります。\n"
    )

    report.append("## 注意点\n")
    report.append(
        "- Slay the Spire は買い切りゲームなので、この分析はそのまま課金分析ではありません。"
        "ただし、カードゲーム運営の考え方を学ぶための題材として使います。"
    )
    report.append(
        "- 公開データにはカードのレアリティ列がないため、Silent のレアカード一覧を手作業で用意しています。"
    )
    report.append(
        "- レアカードは件数が少ないため、平均値がブレやすいです。特に `デッキ採用ラン数` が少ないカードは慎重に読みます。"
    )
    report.append(
        "- 最終デッキに入っていたカードは、深く進んだから手に入った可能性もあります。"
        "そのため、ここでは因果ではなく関係として読みます。\n"
    )

    report.append("## 集計した指標\n")
    report.append("- `デッキ採用ラン数`: 最終デッキにそのレアカードが入っていたラン数")
    report.append("- `平均到達階層`: そのカードが入っていたランの平均到達階層")
    report.append("- `中央到達階層`: そのカードが入っていたランの中央到達階層")
    report.append("- `勝率`: そのカードが入っていたランの勝率")
    report.append("- `平均アセンション`: そのカードが入っていたランの平均アセンション")
    report.append("- `報酬提示回数`: カード報酬で提示された回数")
    report.append("- `報酬ピック回数`: カード報酬で選ばれた回数")
    report.append("- `提示時採用率`: 提示されたときに選ばれた割合。英語でいう `pick_rate_when_offered` に近い指標です。\n")

    report.append("## 結果: 報酬で選ばれた回数順\n")
    report.append(dataframe_to_markdown(summary))
    report.append("")

    report.append("## 件数が5件以上あるカードだけを見る\n")
    report.append(dataframe_to_markdown(reliable))
    report.append("")

    report.append("## グラフ\n")
    report.append(f"- 提示時の選択率: `{GRAPH_PATH.name}`\n")

    report.append("## 読み取りメモ\n")
    report.append(
        "- `提示時採用率` は、提示されたときにどれだけ選ばれたかを見る指標です。"
        "これは強さだけでなく、分かりやすい魅力や期待感の手がかりにもなります。"
    )
    report.append(
        "- `平均到達階層` や `勝率` は、そのカードを持っていたランの結果です。"
        "ただし、カードが原因で深く進んだとはまだ言えません。"
    )
    report.append(
        "- レアカードの楽しさを考えるなら、最終的には「提示された」「選ばれた」「使われた」"
        "「その後も遊んだ」をつなげて見たいです。今回の公開データでは、その一部だけを見ています。"
    )
    report.append("")

    report.append("## 次に考えたいこと\n")
    report.append(
        "次は、レアカードを手に入れたランで到達階層が高いかを見るだけでなく、"
        "提示時の選択率を重視した簡単な「レアカード魅力度」指標を作ることができます。"
    )
    report.append("")

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print(f"Silent normal runs: {len(silent_runs):,}")
    print(f"Wrote report: {REPORT_PATH}")
    print(f"Wrote csv: {CSV_PATH}")
    print(f"Wrote graph: {GRAPH_PATH}")


if __name__ == "__main__":
    main()
