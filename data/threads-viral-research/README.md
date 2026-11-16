> **2026-11-16 最終確定（優先）**：LINE Threads新規原稿は1日6件（共感・ユーモア2、実スタンプのLINEトーク使用例2、実作品紹介2）。自然な会話・用途・少し笑える場面を主軸にし、育児・美容向けの「主婦の会話風」をLINEに一律適用しない。本人が手動で選び確認した人気投稿の構成を参考にするのは、育児・美容・LINE合計18件中0～3件程度、各ジャンル最大1件（LINE最大1件）の試験枠のみ。適切なメモがなければ全件通常の基本形式。火曜・金曜の定期人気投稿調査は廃止。18件方針・6件用予約コードの未実装は `tsukuyomi3356/rakuten-threads-auto/operations/THREADS_18_POST_NATURAL_COPY_AND_TREND_RESEARCH_POLICY_2026-11-16.md` と移行チェックリストを優先する。**旧10件コード・既存予約・トリガーは変更しない**。

# Threads人気投稿調査・日々の原稿改善｜LINEスタンプ

## 目的
本人が手動で見つけた**実在するThreads投稿の確認できた特徴**をGitHubに記録し、毎日22:15のChatGPTタスクがLINE6件のうち**最大1件のみ**必要に応じて試用する。大半は従来の自然な共感・ユーモア・使用場面・商品紹介の基本形式で作る。データを集めるための自動調査は行わない。

## データ保存先
- 唯一の最新参照ファイル：[`observations.json`](observations.json)。
- 初期状態は `observations=[]` / `reusable_patterns=[]`。**確認済みの人気投稿はまだ1件も保存されていない**。例示・未確認データで埋めない。
- 本人が手動調査した実投稿URL・文章の特徴・確認できる反応数・観測日時（または画像）をChatGPTに共有し、保存を依頼したときのみ分析。GitHub更新の成功はコミット確認まで断定しない。自動調査・Work調査タスクは使用しない。
- 既存エントリは削除せず、`post_url`で重複を避けて追記する。新しい観測で同一投稿の数値が変わったら観測日時を残す。原則直近20例を優先して使用。実測不明は登録せず「未確認」と別途報告。

## 対象と人気判定
- 対象：LINEスタンプの紹介・LINEスタンプの実際の使い道・作品キャラクター・スタンプ制作に密接に関係する投稿のみ。メルカリ等の一般商品投稿は除外。
- **人気＝「表示」1,000回以上 または いいね100件以上**。**バズ＝「表示」5,000回以上**（バズを優先表示）。数値0と未確認（`null`）を区別。
- 必ず投稿URL、表示回数（`views`）、いいね（`likes`）、確認日時（`observed_at_jst`）、媒体、内容との一致理由（`relevance_reason`）を残す。数字を確認できた手段 `evidence_method` も記録（例：`logged_in_threads_ui`、`user_screenshot`）。必要に応じて投稿日（`posted_at_jst`）を追加。
- ソース画面を直接確認していない本人申告や外部記事は `evidence_method` と `evidence_status=unverified` を明示し、**人気実績として採用しない**。
- `observations` の1件あたり目安：`post_url`, `observed_at_jst`, `views`, `likes`, `evidence_method`, `evidence_status`, `topic`, `relevance_reason`, `hook_type`, `body_structure`, `image_approach`, `adaptation_idea`。未観測フィールドは推測せず `null`。
- `reusable_patterns` は観察から得られた仮説（`pattern_id`, `summary`, `source_post_urls`, `suitable_scenes`, `draft_guidance`, `confidence`）。**成果が出たと断定しない**。

## 毎日22:15 通常Chatで使う手順（LINEの6件/日運用）
1. `observations.json` を読む。空なら既存の標準原稿で準備し、「参考データなし」と記録。**Workは起動しない**。
2. 人気判定とテーマの一致を満たし、根拠がある場合のみ**LINEの6件中最大1件**に限って書き出し・改行・展開など抽象的なヒントを取り入れる。残りは基本型で**独自文章**を書く。他人の本文・画像・体験談は転載しない。
3. 当日の投稿準備記録または分析ファイルへ `reference_post_url`, `applied_pattern_id`, `adaptation_reason` を可能な範囲で記録。元データが空なら `keep_baseline`。
4. 投稿から24時間以上の実績が取得できたら、原稿の改変前後を比較し、次回の `reusable_patterns` の参考にする。売上向上を保証しない。
5. 当日の予約済み原稿を参考データの追加だけで変更しない。元の日時・画像・PR・本人リンク・重複防止とBufferの予約ルールはそのまま。

## 手動収集・安全
- ご本人による手動収集に一本化し、定期調査のためのWork・ChatGPT追加タスク・Meta検索APIは使わない。
- 収集メモが0件なら基本形式を維持。実投稿の根拠がない情報を検証済みにしない。既存予約や予約エンジンは変更しない。
