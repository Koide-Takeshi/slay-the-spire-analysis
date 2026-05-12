"""Step 4: Rare card quadrant analysis.

This script uses the rare-card summary from Step 3 and compares:
- x-axis: 提示時採用率
- y-axis: 勝率

The goal is not to declare a card good or bad, or to make a causal claim. It is
to find cards whose "chosen-ness" and observed run results do not line up
cleanly.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "output"
INPUT_CSV = OUTPUT_DIR / "03_silent_rare_card_summary.csv"
REPORT_PATH = OUTPUT_DIR / "04_rare_card_quadrant.md"
CSV_PATH = OUTPUT_DIR / "04_rare_card_quadrant.csv"
GRAPH_PATH = OUTPUT_DIR / "04_rare_card_quadrant.png"
JP_FONT_PATHS = [
    Path("C:/Windows/Fonts/NotoSansJP-VF.ttf"),
    Path("C:/Windows/Fonts/meiryo.ttc"),
    Path("C:/Windows/Fonts/BIZ-UDGothicR.ttc"),
]


def setup_japanese_font() -> None:
    for font_path in JP_FONT_PATHS:
        if font_path.exists():
            fm.fontManager.addfont(str(font_path))
            font_name = fm.FontProperties(fname=str(font_path)).get_name()
            plt.rcParams["font.family"] = font_name
            return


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


def classify_card(row: pd.Series, adoption_threshold: float, result_threshold: float) -> str:
    high_adoption = row["提示時採用率"] >= adoption_threshold
    high_result = row["勝率"] >= result_threshold

    if high_adoption and high_result:
        return "選ばれやすく結果も良い"
    if high_adoption and not high_result:
        return "選ばれやすいが結果は伸びにくい"
    if not high_adoption and high_result:
        return "結果は良いが選ばれにくい"
    return "選ばれにくく結果も伸びにくい"


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    setup_japanese_font()

    df = pd.read_csv(INPUT_CSV)
    analysis_df = df[
        (df["デッキ採用ラン数"] >= 5)
        & (df["報酬提示回数"] >= 5)
        & df["提示時採用率"].notna()
        & df["勝率"].notna()
    ].copy()

    adoption_threshold = analysis_df["提示時採用率"].median()
    result_threshold = analysis_df["勝率"].median()

    analysis_df["分類"] = analysis_df.apply(
        classify_card,
        axis=1,
        adoption_threshold=adoption_threshold,
        result_threshold=result_threshold,
    )

    analysis_df = analysis_df.sort_values(
        ["分類", "勝率", "提示時採用率"],
        ascending=[True, False, False],
    ).reset_index(drop=True)
    analysis_df.to_csv(CSV_PATH, index=False)

    colors = {
        "選ばれやすく結果も良い": "#59A14F",
        "選ばれやすいが結果は伸びにくい": "#F28E2B",
        "結果は良いが選ばれにくい": "#4E79A7",
        "選ばれにくく結果も伸びにくい": "#9C755F",
    }

    plt.figure(figsize=(10, 7))
    for category, group in analysis_df.groupby("分類"):
        plt.scatter(
            group["提示時採用率"],
            group["勝率"],
            s=group["報酬提示回数"] * 8,
            alpha=0.75,
            label=category,
            color=colors[category],
            edgecolor="white",
            linewidth=0.8,
        )

    for _, row in analysis_df.iterrows():
        plt.annotate(
            row["カード名"],
            (row["提示時採用率"], row["勝率"]),
            xytext=(5, 3),
            textcoords="offset points",
            fontsize=8,
        )

    plt.axvline(adoption_threshold, color="#666666", linestyle="--", linewidth=1)
    plt.axhline(result_threshold, color="#666666", linestyle="--", linewidth=1)
    plt.title("Silentレアカード: 提示時採用率と勝率")
    plt.xlabel("提示時採用率")
    plt.ylabel("勝率")
    plt.xlim(0, 0.85)
    plt.ylim(0, max(analysis_df["勝率"].max() + 0.08, 0.45))
    plt.legend(loc="upper left", fontsize=8)
    plt.tight_layout()
    plt.savefig(GRAPH_PATH, dpi=160)
    plt.close()

    report = []
    report.append("# Step 4: レアカードを「選ばれやすさ」と「結果」で見る\n")
    report.append("## 目的\n")
    report.append(
        "Step 3では、レアカードの提示時採用率と、最終デッキに入っていたランの結果を見ました。"
        "このステップでは、その2つを組み合わせて、カードごとの特徴を4つに分けます。\n"
    )

    report.append("## 使う指標\n")
    report.append("- 横軸: `提示時採用率`。提示されたときにどれくらい選ばれたか。")
    report.append("- 縦軸: `勝率`。そのカードが最終デッキに入っていたランの勝率。")
    report.append("- 点の大きさ: `報酬提示回数`。データ量の目安。")
    report.append(f"- 提示時採用率の基準線: {adoption_threshold:.2f}")
    report.append(f"- 勝率の基準線: {result_threshold:.2f}\n")

    report.append("## 4つの分類\n")
    report.append("- `選ばれやすく結果も良い`: 魅力が伝わり、含まれるランの結果も良く見えるカード。")
    report.append("- `選ばれやすいが結果は伸びにくい`: 魅力的に見えるが、含まれるランの勝率は伸びにくいカード。")
    report.append("- `結果は良いが選ばれにくい`: 含まれるランの結果は良いが、提示時の魅力が伝わりにくいカード。")
    report.append("- `選ばれにくく結果も伸びにくい`: 今回の指標では、魅力も結果も弱めに見えるカード。\n")

    report.append("## 注意点\n")
    report.append(
        "- この分類は因果関係ではありません。特定のレアカードだけが後半限定で出る、"
        "という前提は置かず、あくまでレアカード同士の比較として見ます。"
    )
    report.append(
        "- ただし、最終デッキを基準にしているため、カードを何階で取得したか、"
        "取得後に何階進んだかは分けられていません。"
    )
    report.append(
        "- レアカードは件数が少ないため、勝率や平均到達階層の小さな差は強く解釈しません。\n"
    )

    report.append("## 分類結果\n")
    display_columns = [
        "カード名",
        "英語カード名",
        "分類",
        "提示時採用率",
        "勝率",
        "平均到達階層",
        "デッキ採用ラン数",
        "報酬提示回数",
    ]
    report.append(dataframe_to_markdown(analysis_df[display_columns]))
    report.append("")

    report.append("## グラフ\n")
    report.append(f"- 4象限グラフ: `{GRAPH_PATH.name}`\n")

    report.append("## 読み取りメモ\n")
    report.append(
        "- `死霊化` は、そのカードを含むランの勝率や平均到達階層が高い一方で、提示時採用率は低めです。"
        "今回の指標では「結果は良いが選ばれにくい」候補に見えます。"
        "ただし、取得タイミングを分けていないため、因果としては解釈しません。"
    )
    report.append(
        "- `死体爆破` は提示時採用率が高い一方で、勝率は上位ではありません。"
        "「選ばれやすいが結果は伸びにくい」候補として、魅力と結果のズレを見る材料になります。"
    )
    report.append(
        "- ただし、これはカードの強弱を断定するものではありません。"
        "勝率はアセンション、プレイヤーの熟練度、敵構成、実際にカードを使ったかどうかに影響されます。"
    )
    report.append("")

    report.append("## 次に考えたいこと\n")
    report.append(
        "次は、勝率だけでなく平均到達階層も使って、よりやわらかい参考スコアを作れます。"
        "また、実サービスならカードの提示階層、取得階層、取得後の再挑戦率も集めたいです。"
    )
    report.append("")

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print(f"Wrote report: {REPORT_PATH}")
    print(f"Wrote csv: {CSV_PATH}")
    print(f"Wrote graph: {GRAPH_PATH}")


if __name__ == "__main__":
    main()
