"""Step 1: Slay the Spire run data overview.

This script is intentionally simple and verbose because it is also a learning
artifact. The goal is to understand what is inside the public run data before
making any engagement metric.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "2020-09-28-18-48#1193.json.gz"
OUTPUT_DIR = ROOT / "output"
REPORT_PATH = OUTPUT_DIR / "01_data_overview.md"
CSV_PATH = OUTPUT_DIR / "01_runs_table_sample.csv"


def load_runs() -> list[dict]:
    """Load raw JSON and return a list of run event dictionaries."""
    with gzip.open(DATA_PATH, "rt", encoding="utf-8") as f:
        raw = json.load(f)

    # This data file stores each record as {"event": {...}}.
    return [record["event"] for record in raw]


def list_length(value) -> int:
    """Return list length, or 0 when the value is missing/not a list."""
    if isinstance(value, list):
        return len(value)
    return 0


def make_runs_table(runs: list[dict]) -> pd.DataFrame:
    """Convert nested run dictionaries into a beginner-friendly flat table."""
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
                "score": run.get("score"),
                "gold": run.get("gold"),
                "deck_size": list_length(run.get("master_deck")),
                "relic_count": list_length(run.get("relics")),
                "damage_event_count": list_length(run.get("damage_taken")),
                "card_choice_count": list_length(run.get("card_choices")),
                "is_daily": run.get("is_daily"),
                "is_trial": run.get("is_trial"),
                "chose_seed": run.get("chose_seed"),
            }
        )
    return pd.DataFrame(rows)


def format_bool_rate(series: pd.Series) -> str:
    """Format a boolean mean as a percentage string."""
    return f"{series.mean() * 100:.1f}%"


def dataframe_to_markdown(df: pd.DataFrame) -> str:
    """Create a small Markdown table without optional dependencies."""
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


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    runs = load_runs()
    df = make_runs_table(runs)
    df.to_csv(CSV_PATH, index=False)

    first_run = runs[0]
    keys = sorted(first_run.keys())

    character_summary = (
        df.groupby("character", dropna=False)
        .agg(
            runs=("play_id", "count"),
            avg_floor=("floor_reached", "mean"),
            win_rate=("victory", "mean"),
            avg_playtime=("playtime", "mean"),
            avg_deck_size=("deck_size", "mean"),
            avg_relic_count=("relic_count", "mean"),
        )
        .sort_values("runs", ascending=False)
        .reset_index()
    )

    ascension_summary = (
        df.groupby("ascension_level", dropna=False)
        .agg(
            runs=("play_id", "count"),
            avg_floor=("floor_reached", "mean"),
            win_rate=("victory", "mean"),
        )
        .sort_values("ascension_level")
        .reset_index()
    )

    normal_runs = df[
        (df["is_daily"] == False)
        & (df["is_trial"] == False)
        & (df["chose_seed"] == False)
        & (df["floor_reached"] > 0)
    ]

    report = []
    report.append("# Step 1: データの中身を眺める\n")
    report.append("## 目的\n")
    report.append(
        "いきなり高度な分析をせず、まずは公開データに何が入っているかを確認します。"
        "この段階では、正解を出すことよりも「何が見えて、何が見えないか」を理解することを重視します。\n"
    )

    report.append("## データ全体\n")
    report.append(f"- 読み込んだラン数: {len(df):,}")
    report.append(f"- 表にした列数: {len(df.columns):,}")
    report.append(f"- 通常ランとして扱いやすそうなラン数: {len(normal_runs):,}")
    report.append(f"- 勝率: {format_bool_rate(df['victory'])}")
    report.append(f"- 平均到達階層: {df['floor_reached'].mean():.1f}")
    report.append(f"- 平均プレイ時間: {df['playtime'].mean():.1f} 秒\n")

    report.append("## 1件目のデータに含まれる主な項目\n")
    for key in keys:
        value = first_run.get(key)
        value_type = type(value).__name__
        if isinstance(value, list):
            detail = f"list, 要素数 {len(value)}"
        else:
            detail = value_type
        report.append(f"- `{key}`: {detail}")
    report.append("")

    report.append("## 初心者向けに表へ取り出した列\n")
    column_notes = {
        "play_id": "ランを識別するID。ユーザーIDとは限らない点に注意。",
        "character": "使用キャラクター。",
        "floor_reached": "到達階層。ラン内でどこまで進んだかを見る基本指標。",
        "victory": "勝利したかどうか。",
        "ascension_level": "難易度に近い値。高いほど基本的に難しい。",
        "playtime": "プレイ時間。長いほど楽しいとは限らないが、行動量の手がかりになる。",
        "score": "ゲーム内スコア。",
        "gold": "終了時の所持ゴールド。",
        "deck_size": "最終デッキのカード枚数。",
        "relic_count": "所持レリック数。",
        "damage_event_count": "記録されている戦闘被ダメージイベント数。",
        "card_choice_count": "カード選択イベント数。",
        "is_daily": "デイリーランかどうか。",
        "is_trial": "トライアルかどうか。",
        "chose_seed": "シードを指定したかどうか。",
    }
    for column, note in column_notes.items():
        report.append(f"- `{column}`: {note}")
    report.append("")

    report.append("## キャラクター別の基本集計\n")
    report.append(dataframe_to_markdown(character_summary))
    report.append("")

    report.append("## アセンション別の基本集計\n")
    report.append(dataframe_to_markdown(ascension_summary))
    report.append("")

    report.append("## この時点で分かったこと\n")
    report.append(
        "- 公開データには、ラン単位の行動はかなり詳しく入っています。"
        "到達階層、勝敗、デッキ、レリック、被ダメージなどは分析に使えそうです。"
    )
    report.append(
        "- 一方で、同じユーザーが翌日も遊んだかは、このファイルだけでは直接分かりません。"
        "そのため、本当の継続率ではなく、まずはラン内の進み方を代理指標として扱います。"
    )
    report.append(
        "- `play_id` はランIDとしては使えますが、ユーザーIDとして扱うのは危険です。"
        "ここを誤解しないことが、分析の信頼性に関わります。"
    )
    report.append("")

    report.append("## 次に見ること\n")
    report.append(
        "次は、到達階層・勝率・プレイ時間をキャラクターや難易度ごとに比べます。"
        "まずはシンプルな集計とグラフで、データの癖をつかみます。"
    )
    report.append("")

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print(f"Loaded runs: {len(df):,}")
    print(f"Wrote report: {REPORT_PATH}")
    print(f"Wrote sample table: {CSV_PATH}")


if __name__ == "__main__":
    main()
