"""Step 2: Basic metrics for run-level engagement proxies.

This script keeps the analysis simple:
- How far do runs reach?
- How often do runs end in victory?
- How do these differ by character and ascension level?

The goal is to learn the shape of the data before building a custom score.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "2020-09-28-18-48#1193.json.gz"
OUTPUT_DIR = ROOT / "output"
REPORT_PATH = OUTPUT_DIR / "02_basic_metrics.md"


def load_runs() -> list[dict]:
    with gzip.open(DATA_PATH, "rt", encoding="utf-8") as f:
        raw = json.load(f)
    return [record["event"] for record in raw]


def list_length(value) -> int:
    if isinstance(value, list):
        return len(value)
    return 0


def make_runs_table(runs: list[dict]) -> pd.DataFrame:
    rows = []
    for run in runs:
        rows.append(
            {
                "play_id": run.get("play_id"),
                "character": run.get("character_chosen"),
                "floor_reached": run.get("floor_reached"),
                "victory": run.get("victory"),
                "ascension_level": run.get("ascension_level"),
                "playtime": run.get("playtime"),
                "deck_size": list_length(run.get("master_deck")),
                "relic_count": list_length(run.get("relics")),
                "is_daily": run.get("is_daily"),
                "is_trial": run.get("is_trial"),
                "chose_seed": run.get("chose_seed"),
            }
        )
    return pd.DataFrame(rows)


def normal_run_filter(df: pd.DataFrame) -> pd.Series:
    """Filter out special runs and floor 0 records for easier comparison."""
    return (
        (df["is_daily"] == False)
        & (df["is_trial"] == False)
        & (df["chose_seed"] == False)
        & (df["floor_reached"] > 0)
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


def save_floor_histogram(df: pd.DataFrame) -> Path:
    path = OUTPUT_DIR / "02_floor_reached_histogram.png"
    plt.figure(figsize=(8, 5))
    plt.hist(df["floor_reached"], bins=range(1, 58, 3), color="#4C78A8", edgecolor="white")
    plt.title("Floor Reached Distribution")
    plt.xlabel("Floor reached")
    plt.ylabel("Runs")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def save_character_bar(summary: pd.DataFrame) -> Path:
    path = OUTPUT_DIR / "02_character_avg_floor.png"
    plt.figure(figsize=(7, 5))
    plt.bar(summary["character"], summary["avg_floor"], color="#59A14F")
    plt.title("Average Floor by Character")
    plt.xlabel("Character")
    plt.ylabel("Average floor reached")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def save_ascension_line(summary: pd.DataFrame) -> Path:
    path = OUTPUT_DIR / "02_ascension_metrics.png"
    fig, ax1 = plt.subplots(figsize=(9, 5))
    ax1.plot(summary["ascension_level"], summary["avg_floor"], marker="o", color="#4C78A8")
    ax1.set_xlabel("Ascension level")
    ax1.set_ylabel("Average floor reached", color="#4C78A8")
    ax1.tick_params(axis="y", labelcolor="#4C78A8")

    ax2 = ax1.twinx()
    ax2.plot(summary["ascension_level"], summary["win_rate"], marker="o", color="#E15759")
    ax2.set_ylabel("Win rate", color="#E15759")
    ax2.tick_params(axis="y", labelcolor="#E15759")

    plt.title("Average Floor and Win Rate by Ascension")
    fig.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
    return path


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    df = make_runs_table(load_runs())
    normal_df = df[normal_run_filter(df)].copy()

    character_summary = (
        normal_df.groupby("character")
        .agg(
            runs=("play_id", "count"),
            avg_floor=("floor_reached", "mean"),
            median_floor=("floor_reached", "median"),
            win_rate=("victory", "mean"),
            avg_playtime_min=("playtime", lambda x: x.mean() / 60),
            avg_deck_size=("deck_size", "mean"),
            avg_relic_count=("relic_count", "mean"),
        )
        .sort_values("avg_floor", ascending=False)
        .reset_index()
    )

    ascension_summary = (
        normal_df.groupby("ascension_level")
        .agg(
            runs=("play_id", "count"),
            avg_floor=("floor_reached", "mean"),
            median_floor=("floor_reached", "median"),
            win_rate=("victory", "mean"),
        )
        .sort_values("ascension_level")
        .reset_index()
    )

    hist_path = save_floor_histogram(normal_df)
    character_path = save_character_bar(character_summary)
    ascension_path = save_ascension_line(ascension_summary)

    report = []
    report.append("# Step 2: 基本指標を見る\n")
    report.append("## 目的\n")
    report.append(
        "このステップでは、独自のスコアを作る前に、到達階層・勝率・プレイ時間といった"
        "素朴な指標を確認します。まずはシンプルな数字でデータの癖をつかみます。\n"
    )

    report.append("## 使ったデータ\n")
    report.append(f"- 全ラン数: {len(df):,}")
    report.append(f"- 通常ランとして分析した数: {len(normal_df):,}")
    report.append("- 除外したもの: デイリーラン、トライアル、シード指定、floor 0 のラン\n")

    report.append("## 全体の基本指標\n")
    report.append(f"- 平均到達階層: {normal_df['floor_reached'].mean():.1f}")
    report.append(f"- 中央到達階層: {normal_df['floor_reached'].median():.1f}")
    report.append(f"- 勝率: {normal_df['victory'].mean() * 100:.1f}%")
    report.append(f"- 平均プレイ時間: {normal_df['playtime'].mean() / 60:.1f} 分\n")

    report.append("## グラフ\n")
    report.append(f"- 到達階層の分布: `{hist_path.name}`")
    report.append(f"- キャラクター別の平均到達階層: `{character_path.name}`")
    report.append(f"- アセンション別の平均到達階層と勝率: `{ascension_path.name}`\n")

    report.append("## キャラクター別\n")
    report.append(dataframe_to_markdown(character_summary))
    report.append("")

    report.append("## アセンション別\n")
    report.append(dataframe_to_markdown(ascension_summary))
    report.append("")

    report.append("## 読み取りメモ\n")
    report.append(
        "- このデータではキャラクターごとの平均到達階層に大きな差はありません。"
        "ただしラン数や難易度の偏りがあるため、ここだけでキャラクター性能を判断するのは危険です。"
    )
    report.append(
        "- 高アセンションでは平均到達階層や勝率が低くなりやすく、難易度補正の必要性が見えます。"
        "カードやレリックを比較するときも、難易度を無視すると誤解しやすくなります。"
    )
    report.append(
        "- 到達階層は分かりやすい代理指標ですが、楽しさそのものではありません。"
        "次のステップでは、カードやレリックとの関係を見る前に、この指標の意味と限界を整理します。"
    )
    report.append("")

    report.append("## 次に見ること\n")
    report.append(
        "次は、カードやレリックを持っていたランがどのくらい深く進んでいるかを見ます。"
        "ただし、深く進んだからカードやレリックが増えた可能性もあるため、因果関係とは分けて考えます。"
    )
    report.append("")

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print(f"Normal runs: {len(normal_df):,}")
    print(f"Wrote report: {REPORT_PATH}")
    print(f"Wrote graph: {hist_path}")
    print(f"Wrote graph: {character_path}")
    print(f"Wrote graph: {ascension_path}")


if __name__ == "__main__":
    main()
