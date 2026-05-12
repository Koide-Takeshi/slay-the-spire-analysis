"""Step 5: Prototype a reference score for rare-card experience.

This is a simple, explainable reference score for learning purposes. It combines:
- 選びたくなるか: 提示時採用率
- 選んだ後の手応え: 平均到達階層 and 勝率

It is not a true fun score or a causal ranking. The goal is to practice turning
a product question into a measurable proxy while clearly explaining the limits.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "output"
INPUT_CSV = OUTPUT_DIR / "03_silent_rare_card_summary.csv"
REPORT_PATH = OUTPUT_DIR / "05_rare_card_experience_score.md"
CSV_PATH = OUTPUT_DIR / "05_rare_card_experience_score.csv"
SCORE_GRAPH_PATH = OUTPUT_DIR / "05_rare_card_experience_score.png"
GAP_GRAPH_PATH = OUTPUT_DIR / "05_rare_card_gap.png"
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


def min_max_score(series: pd.Series) -> pd.Series:
    """Scale a numeric series to 0-100."""
    min_value = series.min()
    max_value = series.max()
    if max_value == min_value:
        return pd.Series([50.0] * len(series), index=series.index)
    return (series - min_value) / (max_value - min_value) * 100


def dataframe_to_markdown(df: pd.DataFrame) -> str:
    display_df = df.copy()
    for column in display_df.columns:
        if pd.api.types.is_float_dtype(display_df[column]):
            display_df[column] = display_df[column].map(lambda x: f"{x:.1f}")

    headers = [str(column) for column in display_df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in display_df.iterrows():
        lines.append("| " + " | ".join(str(value) for value in row.tolist()) + " |")
    return "\n".join(lines)


def classify_gap(gap: float) -> str:
    if gap >= 25:
        return "結果は良いが魅力が伝わりにくい"
    if gap <= -25:
        return "選ばれやすいが結果は伸びにくい"
    return "魅力と結果のバランス型"


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    setup_japanese_font()

    df = pd.read_csv(INPUT_CSV)
    analysis_df = df[
        (df["デッキ採用ラン数"] >= 5)
        & (df["報酬提示回数"] >= 5)
        & df["提示時採用率"].notna()
        & df["平均到達階層"].notna()
        & df["勝率"].notna()
    ].copy()

    analysis_df["採用魅力度スコア"] = min_max_score(analysis_df["提示時採用率"])
    analysis_df["到達階層スコア"] = min_max_score(analysis_df["平均到達階層"])
    analysis_df["勝率スコア"] = min_max_score(analysis_df["勝率"])
    analysis_df["ラン結果スコア"] = (
        analysis_df["到達階層スコア"] * 0.5 + analysis_df["勝率スコア"] * 0.5
    )
    analysis_df["レアカード体験スコア"] = (
        analysis_df["採用魅力度スコア"] * 0.5 + analysis_df["ラン結果スコア"] * 0.5
    )
    analysis_df["結果と採用のズレ"] = (
        analysis_df["ラン結果スコア"] - analysis_df["採用魅力度スコア"]
    )
    analysis_df["ズレ分類"] = analysis_df["結果と採用のズレ"].map(classify_gap)

    analysis_df = analysis_df.sort_values(
        "レアカード体験スコア", ascending=False
    ).reset_index(drop=True)
    analysis_df.to_csv(CSV_PATH, index=False)

    score_plot_df = analysis_df.sort_values("レアカード体験スコア", ascending=True)
    plt.figure(figsize=(9, 7))
    plt.barh(
        score_plot_df["カード名"],
        score_plot_df["レアカード体験スコア"],
        color="#59A14F",
    )
    plt.title("レアカード体験の参考スコア（探索用）")
    plt.xlabel("参考スコア")
    plt.ylabel("カード名")
    plt.xlim(0, 100)
    plt.tight_layout()
    plt.savefig(SCORE_GRAPH_PATH, dpi=160)
    plt.close()

    gap_plot_df = analysis_df.sort_values("結果と採用のズレ", ascending=True)
    gap_colors = [
        "#F28E2B" if value < 0 else "#4E79A7"
        for value in gap_plot_df["結果と採用のズレ"]
    ]
    plt.figure(figsize=(9, 7))
    plt.barh(gap_plot_df["カード名"], gap_plot_df["結果と採用のズレ"], color=gap_colors)
    plt.axvline(0, color="#333333", linewidth=1)
    plt.title("ラン結果スコア − 採用魅力度スコア")
    plt.xlabel("結果と採用のズレ")
    plt.ylabel("カード名")
    plt.tight_layout()
    plt.savefig(GAP_GRAPH_PATH, dpi=160)
    plt.close()

    report = []
    report.append("# Step 5: レアカード体験の参考スコアを作る\n")
    report.append("## 目的\n")
    report.append(
        "ここでは、レアカードの楽しさに近そうな手がかりを、1つの参考スコアにまとめます。"
        "ただし、このスコアは楽しさそのものではありません。"
        "また、カードの強さや因果関係を示すランキングでもありません。"
        "あくまで、選びたくなるか、選んだ後のランがどうだったかを組み合わせ、"
        "追加で見る候補を探すための代理指標です。\n"
    )

    report.append("## スコアの考え方\n")
    report.append("- `採用魅力度スコア`: 提示時採用率を0〜100に変換したもの。")
    report.append("- `到達階層スコア`: 平均到達階層を0〜100に変換したもの。")
    report.append("- `勝率スコア`: 勝率を0〜100に変換したもの。")
    report.append("- `ラン結果スコア`: 到達階層スコアと勝率スコアの平均。")
    report.append("- `レアカード体験スコア`: 採用魅力度スコアとラン結果スコアの平均。探索用の参考値。")
    report.append("- `結果と採用のズレ`: ラン結果スコア − 採用魅力度スコア。\n")

    report.append("式で書くと、今回は次のようにしています。\n")
    report.append("```text")
    report.append("ラン結果スコア = 到達階層スコア * 0.5 + 勝率スコア * 0.5")
    report.append("レアカード体験スコア = 採用魅力度スコア * 0.5 + ラン結果スコア * 0.5")
    report.append("結果と採用のズレ = ラン結果スコア - 採用魅力度スコア")
    report.append("```\n")

    report.append("## なぜこのスコアにするのか\n")
    report.append(
        "楽しさを考えるとき、単に勝てるカードだけを見ると、プレイヤーが"
        "「選びたい」と感じたかが抜け落ちます。逆に、選ばれやすさだけを見ると、"
        "選んだ後に楽しいランになったかが分かりません。"
        "そこで今回は、選ばれやすさとラン結果を半分ずつ見ることにしました。\n"
    )

    report.append("## 注意点\n")
    report.append(
        "- 重みの `0.5` は仮の置き方です。正解ではなく、説明しやすさを優先しています。"
    )
    report.append(
        "- 勝率や到達階層は、アセンション、プレイヤーの熟練度、敵構成にも影響されます。"
    )
    report.append(
        "- 特定のレアカードだけが後半限定で出る、という前提は置きません。"
        "ただし、最終デッキを基準にしているため、カードを何階で取得したか、"
        "取得後に何階進んだかは分けられていません。"
    )
    report.append(
        "- レアカードは件数が少ないため、勝率や平均到達階層の小さな差は大きくブレます。"
    )
    report.append(
        "- Min-Max 正規化は外れ値に弱く、`ズレ分類` の閾値も仮置きです。"
        "そのため、0.1単位の数値差や分類境界を強く解釈しません。"
    )
    report.append(
        "- 最終デッキに入っていたことと、実際に楽しく使われたことは同じではありません。"
    )
    report.append(
        "- 今回のスコアは、カードの強弱を断定するものではなく、追加調査の候補を見つけるためのものです。\n"
    )

    display_columns = [
        "カード名",
        "英語カード名",
        "レアカード体験スコア",
        "採用魅力度スコア",
        "ラン結果スコア",
        "結果と採用のズレ",
        "ズレ分類",
        "提示時採用率",
        "勝率",
        "平均到達階層",
        "報酬提示回数",
    ]
    report.append("## 参考スコア結果\n")
    report.append(dataframe_to_markdown(analysis_df[display_columns]))
    report.append("")

    report.append("## グラフ\n")
    report.append(f"- レアカード体験の参考スコア: `{SCORE_GRAPH_PATH.name}`")
    report.append(f"- 結果と採用のズレ: `{GAP_GRAPH_PATH.name}`\n")

    report.append("## 読み取りメモ\n")
    report.append(
        "- `アドレナリン` や `残像` は、選ばれやすさと結果の両方が高く、今回の参考スコアでは高く出ます。"
    )
    report.append(
        "- `死霊化` はラン結果スコアが高い一方で、採用魅力度スコアが低く、"
        "魅力が伝わりにくいカード候補として見えます。"
        "ただし、取得タイミングを分けていないため、因果としては解釈しません。"
    )
    report.append(
        "- `死体爆破` は採用魅力度スコアが高い一方で、ラン結果スコアはそこまで高くありません。"
        "これは、選ばれやすさと結果のズレを見る材料になります。"
    )
    report.append("")

    report.append("## 次に考えたいこと\n")
    report.append(
        "このスコアをより良くするには、カードを実際に使った回数、使ったターン、"
        "取得後の再挑戦率、ラン終了後の満足度などが必要です。"
        "公開データでは足りないため、次は実サービスならどんなデータを集めるべきかを整理します。"
    )
    report.append("")

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print(f"Wrote report: {REPORT_PATH}")
    print(f"Wrote csv: {CSV_PATH}")
    print(f"Wrote graph: {SCORE_GRAPH_PATH}")
    print(f"Wrote graph: {GAP_GRAPH_PATH}")


if __name__ == "__main__":
    main()
