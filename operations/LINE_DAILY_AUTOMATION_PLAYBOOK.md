# LINEスタンプ Threads｜翌日10セット自動予約の標準手順

最終更新: 2026-11-01 JST。XはBuffer連携解除済みで一切予約しない。

## 成功記録（再発防止の基準）

- 2026-11-01分: Threads @tsukuyomi3356 の親＋返信10セットすべてBuffer読戻し確認済み。
- 既存1件は `ledger/reservations-2026-11-01.json` に保護して保存、新規9件は GitHub Actions `41219007896` が作成。10件すべて `state=verified`。
- 公式画像は公開 `tsukuyomi3356/line-sticker-promo-assets` に同一リポジトリの標準 `GITHUB_TOKEN`（contents:write）で生成・保存。クロスリポジトリ用の `ASSETS_REPO_TOKEN` は不要。
- 作品の実枚数は16/24/32/40など公式ページと照合して扱う。新規Threadsは親に「一覧画像→同一作品のメイン画像」の2枚、返信にはURL単独最終行。親+返信で1予約。
- 過去の成功経路を読む前に、新しい認証方式や代替アカウントを追加しない。

## 毎日22:30 JST以降の順序（通常Chat）

1. 既存Buffer投稿・台帳・直近の実行状態を読み、翌日にまだ予定がない10作品を作者 `242076` の公式LINE STOREで選ぶ。過去同一作品の連投や同文を禁止。
2. 公開画像リポジトリ `line-sticker-promo-assets` の `operations/daily-requests/YYYY-MM-DD.json` を、新しい日付につき**一度だけ**作る。形式は `{"date":"YYYY-MM-DD","author_id":"242076","sticker_ids":["10個の公式商品ID"]}`。このファイルの新規pushが `.github/workflows/daily-line-artwork.yml` を起動する。
3. 画像Actionは公式ページから全点を取得し一覧JPEG＋同一作品単体画像を照合、公開画像とmanifestを自リポジトリへcommitする。**GitHub実行成功だけでは画像検証完了としない。** 各manifestの `count,official_sources,image_sha256,main_image_url,main_image_sha256,sticker_id` と公開画像のSHAを確認する。公開commit SHA入りの不変URLを使用する。
4. 各作品の親文・返信・公式実在ワード2〜3件・用途・実枚数・正しい販売URL・自然な揺らぎの予約日時を作る。 `requests/daily-YYYY-MM-DD.json` の全10作品を検証し、承認根拠がない `ready/approved=true` を禁止。既存予約がある場合はそれを履歴から除外し同日全10セットを重複なく扱う。
5. 予約前に `BUFFER_API_KEY` で対象Threadsチャンネル、全履歴、予約待ち件数（無料キュー上限10）、同作品・同文・60分間隔（昼特例）を確認。Actionsの直列・一回限りの予約を使用し、未知のBuffer作成結果は絶対再送しない。
6. 23:00 JSTの既存 `main/.github/workflows/line-nightly-reservation.yml` は運用ブランチ `feature/safe-daily-promo-20261021` をcheckoutする。翌日リクエストと `operations/execute-daily.json` の `date=翌日,next_day=true,write=true,verify_only=false`、同日分析ファイル等すべて揃ったときだけ予約を実行する。それ以外は安全スキップ。
7. 結果は `ledger/reservations-YYYY-MM-DD.json` のBuffer予約ID、チャンネル、日時、親・返信、一覧画像＋mainの順序が読戻し一致した `verified` の件数だけを予約完了と報告。公開成功は予約時刻後に別確認。

## トラブル時

- `ASSETS_REPO_TOKEN_MISSING` はprivate→publicの旧テスト専用の認証不足。まず **public assets repo自身の標準Action**を使う。
- `PREPARED_NOT_BUFFER_RESERVED` / `ARTWORK_READY_NOT_BUFFER_RESERVED` は画像準備段階で、Buffer予約ではない。
- `STOPPED_SAFE`、Buffer readback不一致、投稿ID不明、画像の枚数・ハッシュ不一致のときは安全停止。原因・段階・既存成功件数を記録し、同じキューをそのまま再送しない。
- Work/Cloud Browserには自動切替しない。Xを復活させない。日付を越えた旧リクエストは繰越しない。
