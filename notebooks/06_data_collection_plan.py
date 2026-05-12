"""Step 6: Data collection plan for measuring fun more directly.

The public run data is useful, but it cannot answer user-level retention or
subjective fun directly. This step turns the analysis limits into a practical
event-log design.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "output"
REPORT_PATH = OUTPUT_DIR / "06_data_collection_plan.md"
CSV_PATH = OUTPUT_DIR / "06_event_log_design.csv"


EVENT_ROWS = [
    {
        "イベント名": "session_start",
        "記録タイミング": "ゲームを起動し、プレイ可能な状態になったとき",
        "主な項目": "user_id, session_id, timestamp, platform, app_version",
        "このログで作る指標": "D1継続率, D7継続率",
        "なぜ必要か": "同じユーザーが翌日や7日後にも遊んだかを見るため。継続率は楽しさに近い重要な手がかり。",
        "優先度": "必須",
    },
    {
        "イベント名": "run_start",
        "記録タイミング": "ランを開始したとき",
        "主な項目": "user_id, session_id, run_id, character, ascension_level, timestamp",
        "このログで作る指標": "ラン後再挑戦率",
        "なぜ必要か": "ラン終了後にすぐ次のランを始めたかを見るため。負けてももう一度試したい気持ちの手がかり。",
        "優先度": "必須",
    },
    {
        "イベント名": "run_end",
        "記録タイミング": "死亡、勝利、放棄などでランが終わったとき",
        "主な項目": "user_id, run_id, end_reason, floor_reached, victory, playtime, current_hp, max_hp, gold",
        "このログで作る指標": "ラン後再挑戦率, 敗北後再挑戦率, 有利サレンダー率",
        "なぜ必要か": "死亡・勝利・サレンダーを分けるため。有利そうな状況でサレンダーした場合は、退屈・面倒・不満の候補として見る。",
        "優先度": "必須",
    },
    {
        "イベント名": "card_reward_shown",
        "記録タイミング": "カード報酬が提示されたとき",
        "主な項目": "user_id, run_id, floor, offered_cards, card_rarities",
        "このログで作る指標": "提示時採用率",
        "なぜ必要か": "カードが選ばれなかった回数も含めて、提示されたときに選びたいと思われたかを見るため。",
        "優先度": "必須",
    },
    {
        "イベント名": "card_reward_selected",
        "記録タイミング": "カード報酬でカードを選ぶ、またはスキップしたとき",
        "主な項目": "user_id, run_id, floor, selected_card, skipped, card_rarity",
        "このログで作る指標": "提示時採用率, レアカード取得後再挑戦率",
        "なぜ必要か": "どのカードを選んだかを、その後のラン終了や再挑戦とつなげるため。",
        "優先度": "必須",
    },
    {
        "イベント名": "retry_after_run",
        "記録タイミング": "ラン終了後、一定時間内に次のランを始めたとき",
        "主な項目": "user_id, previous_run_id, new_run_id, interval_seconds",
        "このログで作る指標": "ラン後再挑戦率, 敗北後再挑戦率, レアカード取得後再挑戦率",
        "なぜ必要か": "D1継続率より短い単位で、もう一度遊びたい気持ちを測るため。",
        "優先度": "必須",
    },
    {
        "イベント名": "short_feedback",
        "記録タイミング": "ラン終了後、ごく低頻度で任意表示",
        "主な項目": "user_id, run_id, rating, selected_reason",
        "このログで作る指標": "主観満足度",
        "なぜ必要か": "うれしかったかを行動ログだけで直接測るのは難しいため、任意の短い回答で補助する。",
        "優先度": "余裕があれば",
    },
]


METRIC_ROWS = [
    {
        "指標名": "D1継続率",
        "計算イメージ": "初回プレイ日の翌日に再訪したユーザー数 ÷ 初回プレイユーザー数",
        "意味": "また遊びたいと思ったかの強い手がかり",
        "必要イベント": "session_start",
    },
    {
        "指標名": "ラン後再挑戦率",
        "計算イメージ": "run_end後、一定時間内にrun_startした数 ÷ run_end数",
        "意味": "負けても続けたい、もう一度試したい気持ちの手がかり",
        "必要イベント": "run_end, run_start, retry_after_run",
    },
    {
        "指標名": "提示時採用率",
        "計算イメージ": "カードが選ばれた回数 ÷ カードが提示された回数",
        "意味": "そのカードを選びたいと思わせられているか",
        "必要イベント": "card_reward_shown, card_reward_selected",
    },
    {
        "指標名": "取得後再挑戦率",
        "計算イメージ": "特定カード取得ラン後に再挑戦したユーザー数 ÷ そのカード取得ユーザー数",
        "意味": "カード体験が次のプレイ意欲につながったか",
        "必要イベント": "card_reward_selected, run_end, retry_after_run",
    },
    {
        "指標名": "主観満足度",
        "計算イメージ": "ラン終了後の任意アンケート平均",
        "意味": "行動データでは見えない楽しかった/悔しかった感情",
        "必要イベント": "short_feedback",
    },
    {
        "指標名": "有利サレンダー率",
        "計算イメージ": "HPやゴールドなどが十分ある状態でサレンダーした数 ÷ サレンダー数",
        "意味": "勝てないからではなく、退屈・面倒・不満でやめた可能性の手がかり",
        "必要イベント": "run_end",
    },
]


def dataframe_to_markdown(df: pd.DataFrame) -> str:
    headers = [str(column) for column in df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in df.iterrows():
        lines.append("| " + " | ".join(str(value) for value in row.tolist()) + " |")
    return "\n".join(lines)


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)

    event_df = pd.DataFrame(EVENT_ROWS)
    metric_df = pd.DataFrame(METRIC_ROWS)
    event_df.to_csv(CSV_PATH, index=False)

    report = []
    report.append("# Step 6: 実サービスなら集めたいデータを考える\n")
    report.append("## 目的\n")
    report.append(
        "ここまでの分析では、公開ランデータを使って、レアカードが選ばれやすいか、"
        "選んだ後のラン結果がどうだったかを見ました。"
        "ただし、公開データだけでは、ユーザーが本当に楽しかったか、翌日も遊んだか、"
        "負けた後にもう一度遊びたくなったかは直接分かりません。\n"
    )
    report.append(
        "このステップでは、分析で見えなかったことを、実サービスならどんなイベントログで補うか整理します。\n"
    )

    report.append("## 公開データで見えたこと\n")
    report.append("- ラン単位の到達階層、勝敗、プレイ時間")
    report.append("- 最終デッキに入っていたカード")
    report.append("- カード報酬で提示されたカードと選ばれたカード")
    report.append("- 所持レリックや戦闘ごとの被ダメージ\n")

    report.append("## D1継続率・D7継続率とは\n")
    report.append(
        "`D1` は Day 1 の略で、初めて遊んだ日の翌日にまた遊んだかを見る指標です。"
        "`D7` は Day 7 の略で、7日後にも遊んだかを見る指標です。"
        "どちらも、ユーザーがそのゲームをまた遊びたいと思ったかを測る代表的な継続指標です。\n"
    )
    report.append("```text")
    report.append("D1継続率 = 初回プレイ翌日に再訪したユーザー数 ÷ 初回プレイユーザー数")
    report.append("D7継続率 = 初回プレイ7日後に再訪したユーザー数 ÷ 初回プレイユーザー数")
    report.append("```\n")

    report.append("## 公開データだけでは見えないこと\n")
    report.append("- 同じユーザーが翌日も遊んだか。これは継続率を見るうえで重要です。")
    report.append("- ラン終了後にすぐ再挑戦したか。負けてももう一度遊びたいかを見る手がかりになります。")
    report.append("- 負けた後に再挑戦したか、翌日も戻ってきたか。負けに納得感があったかを行動から推測する材料になります。")
    report.append("- 有利な状況でサレンダーしたか。勝てないからではなく、退屈・面倒・不満でやめた可能性があります。")
    report.append("- レアカードを取ってうれしかったか。これは行動ログだけでは直接測りにくいため、短い任意アンケートが必要です。")
    report.append(
        "- カードを実際に使ったか。ただし、常時使うカードとピンチで使うカードがあるため、"
        "単純な使用回数は楽しさの指標としては扱いにくいです。\n"
    )

    report.append("## 見たい指標に必要な最小イベントログ\n")
    report.append(
        "ここでは網羅的なログ一覧ではなく、ユーザーの楽しさに近づくための最小限のログに絞ります。"
        "目的は、継続したか、負けても再挑戦したか、カードを選びたいと思ったか、"
        "本人が楽しかったと感じたかを見ることです。"
        "各イベントは、下の「見たい指標」を作るために必要なものだけに絞っています。\n"
    )
    report.append(dataframe_to_markdown(event_df))
    report.append("")

    report.append("## 見たい指標\n")
    report.append(dataframe_to_markdown(metric_df))
    report.append("")

    report.append("## レアカード分析に特に必要な追加データ\n")
    report.append(
        "- `retry_after_run`: そのカードを選んだランの後、もう一度遊びたくなったかを見るため。"
    )
    report.append(
        "- `short_feedback`: 行動データだけでは分からない、楽しかった/悔しかった/納得したという主観を補うため。"
    )
    report.append("- `card_rarity`: 手作業の対応表ではなく、データとしてレアリティを持たせるため。\n")

    report.append("## この設計で分かるようになること\n")
    report.append(
        "たとえば `死霊化` のように、結果は良いが提示時採用率が低いカードがあった場合、"
        "実サービスのデータでは次のように深掘りできます。\n"
    )
    report.append("- 提示されたときに選ばれないのか")
    report.append("- 選ばれたランの後、再挑戦率が上がるのか")
    report.append("- 負けた後でも翌日戻ってきているのか")
    report.append("- 主観アンケートで楽しかったと答えられているのか\n")

    report.append("## まとめ\n")
    report.append(
        "公開データ分析では、楽しさを直接測ることはできません。"
        "しかし、どこまで見えて、どこから先は追加データが必要かを整理することで、"
        "ゲーム運営で日常的に集めるべきデータ設計につなげられます。"
        "このプロジェクトでは、分析結果そのものだけでなく、"
        "次にどんなデータを集めればより良い問いに答えられるかまで考えることを重視します。"
    )
    report.append("")

    REPORT_PATH.write_text("\n".join(report), encoding="utf-8")

    print(f"Wrote report: {REPORT_PATH}")
    print(f"Wrote csv: {CSV_PATH}")


if __name__ == "__main__":
    main()
