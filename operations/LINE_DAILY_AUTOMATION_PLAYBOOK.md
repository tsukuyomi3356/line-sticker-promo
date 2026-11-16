> **2026-11-16 最終確定（優先）**：LINE Threads新規原稿は1日6件（共感・ユーモア2、実スタンプのLINEトーク使用例2、実作品紹介2）。自然な会話・用途・少し笑える場面を主軸にし、育児・美容向けの「主婦の会話風」をLINEに一律適用しない。本人が手動で選び確認した人気投稿の構成を参考にするのは、育児・美容・LINE合計18件中0～3件程度、各ジャンル最大1件（LINE最大1件）の試験枠のみ。適切なメモがなければ全件通常の基本形式。火曜・金曜の定期人気投稿調査は廃止。18件方針・6件用予約コードの未実装は `tsukuyomi3356/rakuten-threads-auto/operations/THREADS_18_POST_NATURAL_COPY_AND_TREND_RESEARCH_POLICY_2026-11-16.md` と移行チェックリストを優先する。**旧10件コード・既存予約・トリガーは変更しない**。

## 2026-11-16 本人指定：画像再利用・LINE新規制作の上限（最優先）

- 育児・美容は既存AI画像と当該商品の利用権確認済み商品画像を再利用する。日付が変わるたびに新規生成しない。育児は [AI母子, 当該商品]、美容は [当該商品, AI成人女性]。別商品の画像を流用せず、画像・商品・本人URLの一致を予約前後に確認する。
- LINE Threadsの新規画像制作は、その日に新規追加する5作品分のみを対象とし、最大5作品/日。それ以外は本人の販売ページから取得した同作品のキャプチャー、または検証済み既存画像を再利用する。既存トーク画像がある作品は、新規追加作品でも再利用を優先し、作り直さない。
- LINEの第1画像は同作品の実在スタンプを使用したトーク例、第2画像は同作品のスタンプ一覧を維持。販売ページのキャプチャーは同作品の一覧として使用できるが、単体メイン画像をトーク例の代用にしない。既存作品でトーク例がなく制作上限外の場合は別作品の画像や架空のスタンプで埋めず、保留して理由を記録する。
- キャプチャー/再利用/新規制作の区別、作品ID・本人販売URL・画像URL/SHA・照合結果を記録する。画像再利用は同日重複予約の許可を意味しない。既存予約・他日付・予約トリガー・Actions・Secretsは変更しない。

## 2026-11-14 最優先：月詠Threadsの画像をトーク例→一覧へ変更

- 対象はThreads @tsukuyomi3356 の今後の全新規スタンプ宣伝。親画像は2枚を別添付し、**第1画像（左）＝紹介する作品の実在スタンプを使った自然なLINEトーク使用例、第2画像（右）＝同じ作品の全スタンプ一覧**。単体メイン画像だけを添える旧仕様は廃止。実際のSNS表示は端末で変わるため添付順を必ずこの順にする。
- トーク例は2026-11-14作成の縦長画像を基準に、読みやすい吹き出しと日常会話、対象作品のスタンプを大きく配置する。上部の短い見出しは可。「家族との会話に…」等の説明行と下部の宣伝文・販売誘導・注釈は入れない。個人の実トークや実名を転載せず架空の使用例とする。
- スタンプの絵柄・色・元の日本語・収録内容を公式ソースと目視照合し、対象作品のスタンプだけを使用。会話は作品の用途に合わせて作成する。AI生成を使う場合も実在しないスタンプや文言を収録品として見せない。画像生成はChatGPT内蔵画像生成を使い、有料APIは使わない。
- 同じ作品の検証済みトーク例は再利用できる。作品別にトーク画像URL/SHA256、元スタンプ公式URL/SHA256、商品ID、目視確認記録をGitHubに保存。別作品の例を流用せず、不足時は旧単体画像へ戻さず準備不足として報告する。一覧は公式掲載の実点数を保持する。
- 入力互換のため image_url/image_sha256 は一覧、threads_main_image_url/threads_main_image_sha256 はトーク例を格納し、threads_image_layout=conversation_then_catalogue と threads_conversation_evidence を必須にする。mainという旧フィールド名は表示順を意味しない。送信時とreadback時は必ず [トーク例,一覧] に並べる。トーク例URLをofficial_sourcesに偽装せず、同配列には公式スタンプURLだけを残す。
- 親文・返信1件、返信末尾の正しい販売URL、親画像2件・返信画像0件、二重予約防止、既存予約保護は維持。予約前のプレビューと予約後のBuffer読戻しで順番・作品・画像枚数・本文・返信・JST時刻・予約IDを確認する。
- 本日のユーザー依頼による1件の手動Buffer予約テストは通常夜間バッチと区別して許可。方針とタスクを更新してから、既存予約と通常間隔・空き枠を確認し1セットのみ新規予約。テストID/時刻/画像/返信をGitHubへ記録し、夜間処理で重複作成しない。既存予約の差替えや残り9件の予約はこのテストに含めない。

# LINEスタンプ Threads｜翌日10セット自動予約の標準手順

## 2026-11-04 最優先更新: 22:30準備完了後に起動
運用ブランチはfeature/safe-daily-promo-20261021（このPlaybook、requests、operations/execute-daily.json、ledger）。mainからこれらを探さない。画像は公開assets/main。全10件の翌日requestとexecute-dailyを検証・保存読戻し後、mainのoperations/line-nightly-trigger.jsonを対象日と準備commitを付けて更新し既存予約Workflowを起動。予約許可を22:30以降に修正済みであり、23時cronを待つ必要はない。日付跨ぎ00:00〜04:59回復と全安全検査は維持。Action success/skipを予約成功とせずledgerのverified IDを照合する。楽天のリンク不足を理由にLINEの準備を中断しない。

最終更新: 2026-11-01 JST。XはBuffer連携解除済みで一切予約しない。

## 成功記録（再発防止の基準）

- 2026-11-01分: Threads @tsukuyomi3356 の親＋返信10セットすべてBuffer読戻し確認済み。
- 既存1件は `ledger/reservations-2026-11-01.json` に保護して保存、新規9件は GitHub Actions `41219007896` が作成。10件すべて `state=verified`。
- 公式画像は公開 `tsukuyomi3356/line-sticker-promo-assets` に同一リポジトリの標準 `GITHUB_TOKEN`（contents:write）で生成・保存。クロスリポジトリ用の `ASSETS_REPO_TOKEN` は不要。
- 作品の実枚数は16/24/32/40など公式ページと照合して扱う。新規Threadsは親に「同一作品のトーク使用例→全点一覧画像」の2枚、返信にはURL単独最終行。親+返信で1予約。
- 過去の成功経路を読む前に、新しい認証方式や代替アカウントを追加しない。

## 毎日22:30 JST以降の順序（通常Chat）

1. 既存Buffer投稿・台帳・直近の実行状態を読み、翌日にまだ予定がない10作品を作者 `242076` の公式LINE STOREで選ぶ。過去同一作品の連投や同文を禁止。
2. 公開画像リポジトリ `line-sticker-promo-assets` の `operations/daily-requests/YYYY-MM-DD.json` を、新しい日付につき**一度だけ**作る。形式は `{"date":"YYYY-MM-DD","author_id":"242076","sticker_ids":["10個の公式商品ID"]}`。このファイルの新規pushが `.github/workflows/daily-line-artwork.yml` を起動する。
3. 画像Actionは公式ページから全点を取得し一覧JPEG＋同一作品単体画像を照合、公開画像とmanifestを自リポジトリへcommitする。**GitHub実行成功だけでは画像検証完了としない。** 各manifestの `count,official_sources,image_sha256,main_image_url,main_image_sha256,sticker_id` と公開画像のSHAを確認する。公開commit SHA入りの不変URLを使用する。
4. 各作品の親文・返信・公式実在ワード2〜3件・用途・実枚数・正しい販売URL・自然な揺らぎの予約日時を作る。 `requests/daily-YYYY-MM-DD.json` の全10作品を検証し、承認根拠がない `ready/approved=true` を禁止。既存予約がある場合はそれを履歴から除外し同日全10セットを重複なく扱う。
5. 予約前に `BUFFER_API_KEY` で対象Threadsチャンネル、全履歴、予約待ち件数（無料キュー上限10）、同作品・同文・60分間隔（昼特例）を確認。Actionsの直列・一回限りの予約を使用し、未知のBuffer作成結果は絶対再送しない。
6. 23:00 JSTの既存 `main/.github/workflows/line-nightly-reservation.yml` は運用ブランチ `feature/safe-daily-promo-20261021` をcheckoutする。翌日リクエストと `operations/execute-daily.json` の `date=翌日,next_day=true,write=true,verify_only=false`、同日分析ファイル等すべて揃ったときだけ予約を実行する。それ以外は安全スキップ。
7. 結果は `ledger/reservations-YYYY-MM-DD.json` のBuffer予約ID、チャンネル、日時、親・返信、トーク使用例＋一覧画像の順序が読戻し一致した `verified` の件数だけを予約完了と報告。公開成功は予約時刻後に別確認。

## 通常日の所要時間短縮（初回テストと分離）

- 初回の1作品テスト、手動の認証調査、日付限定ワークフローは**通常日には再実施しない**。変更・障害発生時だけ行う。
- 画像は10作品を単一の公開リポジトリActionでバッチ作成。個別のGitHub画面操作を要求しない。
- LINE STOREの商品の実在・枚数、画像のSHA256、日次台帳、Bufferの重複/予約枠は毎回検査するが、既存の成功した画像や変わらないソースを無駄に再生成・再調査しない。
- Buffer作成・読戻しは順序を守り直列実行する。速度優先で並列化、再送、検証省略は行わない。
- 22:30にChatで翌日分を準備し、既存の23:00 JST cronでGitHubが予約する。GitHubやBufferによる遅延はあり得るため、完了時刻を保証しない。
- `line-sticker-promo` は予約コード・台帳・23:00スケジューラの現行リポジトリであり削除対象ではない。 `line-sticker-promo-assets` はBufferから画像を取得させる公開保管庫。どちらも必要。

## トラブル時

- `ASSETS_REPO_TOKEN_MISSING` はprivate→publicの旧テスト専用の認証不足。まず **public assets repo自身の標準Action**を使う。
- `PREPARED_NOT_BUFFER_RESERVED` / `ARTWORK_READY_NOT_BUFFER_RESERVED` は画像準備段階で、Buffer予約ではない。
- `STOPPED_SAFE`、Buffer readback不一致、投稿ID不明、画像の枚数・ハッシュ不一致のときは安全停止。原因・段階・既存成功件数を記録し、同じキューをそのまま再送しない。
- Work/Cloud Browserには自動切替しない。Xを復活させない。日付を越えた旧リクエストは繰越しない。

## 2026-11-01 安全例外：公式説明のみ確認できる場合の引用省略
- 公式画像の枚数・順序・SHA・同一作品は検証しても、画像内の個々の日本語文言を読めない場合がある。その場合、**未確認の文言を創作して2〜3例を引用しない**。返信には公式販売ページの説明で確認できる用途・キャラクター・正確な収録枚数のみを独自文で記載し、実例の「」引用は省略する。
- この場合のみ `verified_examples.method=official_description_no_unverified_quotes`、`words=[]`、`source=公式商品URL`、`description_excerpt=公式商品ページに現存する12文字以上の抜粋`、`image_sha256=一覧画像SHA` を必須とし、`scripts/buffer_reserve_daily.py` がBuffer書込前に公式商品ページの原文との一致を再確認する。公式画像の生成/実枚数/URL/SHA/同一作品照合は従来どおり必須。文言未確認を「確認済み」と報告しない。
- 公式説明からも用途を確認できない場合は保留。これは未検証文言の捏造を防ぐ限定措置で、画像なし投稿・別作品画像・URL推測を許可するものではない。

## 2026-11-01 深夜のGitHubスケジュール遅延対策
- GitHubの2026-10-31分23:00 JST予定の定期Action `41229035913` は実際には2026-11-01 03:21 JSTに起動し、`SKIP_NO_AUTHORIZED_TOMORROW_PLAN` で安全スキップした。定刻実行は保証されない。
- 現行23:00 cronは維持。遅延で日付をまたいだ場合に限り、**対象日当日00:00〜04:59 JST** かつ `operations/execute-daily.json` のdateが当日、write=true、next_day=true、verify_only=false、当日request実在の場合にだけ予約処理を許可する。05:00以降は安全スキップ。
- 下流の予約コードは全10件が**現在時刻+10分より未来**、同一作品/時刻/既存予約と衝突しないこと、Buffer枠・画像・公式説明・SHA・stateを再検査し、1件でも不足なら10件の一括計画を中止する。過去予約の再送、翌々日への繰越し、時刻の勝手な変更は禁止。
- 2026-11-02向け新規予約は23:00 JSTの既存Actionが実際に起動しBuffer IDを照合するまで「未完了」とする。
