# Step 1: データの中身を眺める

## 目的

いきなり高度な分析をせず、まずは公開データに何が入っているかを確認します。この段階では、正解を出すことよりも「何が見えて、何が見えないか」を理解することを重視します。

## データ全体

- 読み込んだラン数: 1,193
- 表にした列数: 15
- 通常ランとして扱いやすそうなラン数: 1,101
- 勝率: 9.8%
- 平均到達階層: 24.5
- 平均プレイ時間: 1550.2 秒

## 1件目のデータに含まれる主な項目

- `ascension_level`: int
- `boss_relics`: list, 要素数 0
- `build_version`: str
- `campfire_choices`: list, 要素数 0
- `campfire_rested`: int
- `campfire_upgraded`: int
- `card_choices`: list, 要素数 0
- `character_chosen`: str
- `chose_seed`: bool
- `circlet_count`: int
- `current_hp_per_floor`: list, 要素数 2
- `damage_taken`: list, 要素数 0
- `event_choices`: list, 要素数 0
- `floor_reached`: int
- `gold`: int
- `gold_per_floor`: list, 要素数 2
- `is_ascension_mode`: bool
- `is_beta`: bool
- `is_daily`: bool
- `is_endless`: bool
- `is_prod`: bool
- `is_trial`: bool
- `item_purchase_floors`: list, 要素数 0
- `items_purchased`: list, 要素数 0
- `items_purged`: list, 要素数 0
- `items_purged_floors`: list, 要素数 0
- `local_time`: str
- `master_deck`: list, 要素数 14
- `max_hp_per_floor`: list, 要素数 2
- `neow_bonus`: str
- `neow_cost`: str
- `path_per_floor`: list, 要素数 0
- `path_taken`: list, 要素数 0
- `play_id`: str
- `player_experience`: int
- `playtime`: int
- `potions_floor_spawned`: list, 要素数 0
- `potions_floor_usage`: list, 要素数 0
- `potions_obtained`: list, 要素数 0
- `purchased_purges`: int
- `relics`: list, 要素数 1
- `relics_obtained`: list, 要素数 0
- `score`: int
- `seed_played`: str
- `seed_source_timestamp`: int
- `timestamp`: int
- `victory`: bool
- `win_rate`: int

## 初心者向けに表へ取り出した列

- `play_id`: ランを識別するID。ユーザーIDとは限らない点に注意。
- `character`: 使用キャラクター。
- `floor_reached`: 到達階層。ラン内でどこまで進んだかを見る基本指標。
- `victory`: 勝利したかどうか。
- `ascension_level`: 難易度に近い値。高いほど基本的に難しい。
- `playtime`: プレイ時間。長いほど楽しいとは限らないが、行動量の手がかりになる。
- `score`: ゲーム内スコア。
- `gold`: 終了時の所持ゴールド。
- `deck_size`: 最終デッキのカード枚数。
- `relic_count`: 所持レリック数。
- `damage_event_count`: 記録されている戦闘被ダメージイベント数。
- `card_choice_count`: カード選択イベント数。
- `is_daily`: デイリーランかどうか。
- `is_trial`: トライアルかどうか。
- `chose_seed`: シードを指定したかどうか。

## キャラクター別の基本集計

| character | runs | avg_floor | win_rate | avg_playtime | avg_deck_size | avg_relic_count |
| --- | --- | --- | --- | --- | --- | --- |
| IRONCLAD | 380 | 24.05 | 0.10 | 1299.52 | 19.70 | 8.25 |
| THE_SILENT | 332 | 24.05 | 0.10 | 1683.04 | 22.52 | 8.08 |
| DEFECT | 271 | 25.03 | 0.10 | 1451.96 | 20.65 | 8.13 |
| WATCHER | 210 | 25.33 | 0.10 | 1920.81 | 20.55 | 8.70 |

## アセンション別の基本集計

| ascension_level | runs | avg_floor | win_rate |
| --- | --- | --- | --- |
| 0 | 355 | 26.10 | 0.11 |
| 1 | 107 | 28.10 | 0.17 |
| 2 | 55 | 25.78 | 0.13 |
| 3 | 56 | 22.73 | 0.05 |
| 4 | 35 | 21.51 | 0.00 |
| 5 | 55 | 26.58 | 0.09 |
| 6 | 34 | 32.41 | 0.15 |
| 7 | 22 | 23.64 | 0.09 |
| 8 | 24 | 29.54 | 0.17 |
| 9 | 34 | 20.24 | 0.06 |
| 10 | 38 | 22.55 | 0.16 |
| 11 | 30 | 23.30 | 0.07 |
| 12 | 24 | 21.75 | 0.08 |
| 13 | 22 | 30.64 | 0.14 |
| 14 | 27 | 24.59 | 0.19 |
| 15 | 16 | 29.56 | 0.19 |
| 16 | 16 | 30.00 | 0.12 |
| 17 | 33 | 20.52 | 0.03 |
| 18 | 40 | 16.75 | 0.05 |
| 19 | 40 | 16.00 | 0.00 |
| 20 | 130 | 20.56 | 0.05 |

## この時点で分かったこと

- 公開データには、ラン単位の行動はかなり詳しく入っています。到達階層、勝敗、デッキ、レリック、被ダメージなどは分析に使えそうです。
- 一方で、同じユーザーが翌日も遊んだかは、このファイルだけでは直接分かりません。そのため、本当の継続率ではなく、まずはラン内の進み方を代理指標として扱います。
- `play_id` はランIDとしては使えますが、ユーザーIDとして扱うのは危険です。ここを誤解しないことが、分析の信頼性に関わります。

## 次に見ること

次は、到達階層・勝率・プレイ時間をキャラクターや難易度ごとに比べます。まずはシンプルな集計とグラフで、データの癖をつかみます。
