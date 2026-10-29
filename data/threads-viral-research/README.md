# Threads人気投稿調査・日々の原稿改善｜LINEスタンプ

## 目的
Workでたまに確認した**他人のThreads投稿の実測数値**を使い、22:40の通常Chatが毎日の投稿文を改善する。単なる数値の保管ではなく、**どの作品・商品に、どの文章パターンを適用したか**まで当日の原稿・分析記録に残す。

## データ保存先
- 唯一の最新参照ファイル：[`observations.json`](observations.json)。
- 初期状態は `observations=[]` / `reusable_patterns=[]`。**確認済みの人気投稿はまだ1件も保存されていない**。例示・未確認データで埋めない。
- Workが将来調査した場合は、ログイン済みThreads画面の数値・URL・観測時刻を小さなJSONまたは表で提出。GitHubの更新は原則通常Chatで行い、**Workに投稿原稿作成・予約・GitHub改修をさせない**。
- 既存エントリは削除せず、`post_url`で重複を避けて追記する。新しい観測で同一投稿の数値が変わったら観測日時を残す。原則直近20例を優先して使用。実測不明は登録せず「未確認」と別途報告。

## 対象と人気判定
- 対象：LINEスタンプの紹介・LINEスタンプの実際の使い道・作品キャラクター・スタンプ制作に密接に関係する投稿のみ。メルカリ等の一般商品投稿は除外。
- **人気＝「表示」1,000回以上 または いいね100件以上**。**バズ＝「表示」5,000回以上**（バズを優先表示）。数値0と未確認（`null`）を区別。
- 必ず投稿URL、表示回数（`views`）、いいね（`likes`）、確認日時（`observed_at_jst`）、媒体、内容との一致理由（`relevance_reason`）を残す。数字を確認できた手段 `evidence_method` も記録（例：`logged_in_threads_ui`、`user_screenshot`）。必要に応じて投稿日（`posted_at_jst`）を追加。
- ソース画面を直接確認していない本人申告や外部記事は `evidence_method` と `evidence_status=unverified` を明示し、**人気実績として採用しない**。
- `observations` の1件あたり目安：`post_url`, `observed_at_jst`, `views`, `likes`, `evidence_method`, `evidence_status`, `topic`, `relevance_reason`, `hook_type`, `body_structure`, `image_approach`, `adaptation_idea`。未観測フィールドは推測せず `null`。
- `reusable_patterns` は観察から得られた仮説（`pattern_id`, `summary`, `source_post_urls`, `suitable_scenes`, `draft_guidance`, `confidence`）。**成果が出たと断定しない**。

## 毎日22:40 通常Chatで使う手順
1. `observations.json` を読む。空なら既存の標準原稿で準備し、「参考データなし」と記録。**Workは起動しない**。
2. 人気判定とテーマの一致を満たし、根拠があるものだけ最大2パターン確認。冒頭フック・改行・問いかけ・画像の見せ方を参考に**独自文章**を書く。他人の本文・画像・体験談は転載しない。
3. 当日の投稿準備記録または分析ファイルへ `reference_post_url`, `applied_pattern_id`, `adaptation_reason` を可能な範囲で記録。元データが空なら `keep_baseline`。
4. 投稿から24時間以上の実績が取得できたら、原稿の改変前後を比較し、次回の `reusable_patterns` の参考にする。売上向上を保証しない。
5. 当日の予約済み原稿を参考データの追加だけで変更しない。元の日時・画像・PR・本人リンク・重複防止とBufferの予約ルールはそのまま。

## Workの節約・安全
- **現在Work調査タスクは作成していない**。残量回復後、ユーザー確認のもとで1回の単発少件数テストから。
- 事前の候補URLを通常ChatやGitHubに用意し、Workは**ログイン済み画面で閲覧数・いいね数を見るだけ**。時間目標3〜5分、1〜2投稿、再ログイン・無制限スクロール・検索の繰り返し・エラー修正・投稿・予約なし。
- 時間目標は強制停止ではないため、ユーザーが残量を確認して継続判断する。Work結果のGitHub反映はChat担当。
