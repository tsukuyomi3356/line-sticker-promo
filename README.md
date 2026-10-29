# LINEスタンプSNS宣伝｜現行自動予約

実行対象ブランチ：`feature/safe-daily-promo-20261021`。
**投稿形式と例外の正本**：[operations/POST_FORMAT_RULES.md](operations/POST_FORMAT_RULES.md)。過去の文書の「親投稿の画像1枚」「親投稿にLINE URLを記載」「毎朝5時から準備」といった指示は、2026-10-28の最新運用に優先しない。

## 通常運用
- ChatGPT毎日22:40 JST：翌日のThreads10セット（各親＋返信）とX10投稿を準備。既存の台帳・分析結果を読み、差分だけ調査する。
- GitHub Actions／Buffer：23:00以降、翌日の予約を実行し本文・画像・時刻・投稿IDを再照合。予約制限、429、認証や権利の未確認時は安全停止。
- Threadsの親画像は**2枚**。左：当該作品の16/24点一覧、右：**同じ作品の単体スタンプ**。URLは親に載せず返信の最終行。Xは従来のURL付き140字以内と一覧画像を維持。
- `requests/daily-YYYY-MM-DD.json` の新規作品に `threads_main_image_url` と `threads_main_image_sha256` を追加。画像は`official_sources`内の実在単体スタンプから選び、公開取得・SHA256・順番を確認する。
- 参考投稿が実測閲覧5000以上またはいいね100以上で作品・使用場面に一致する場合、フック・構成・問いだけ参考にして独自文を作る。参考URL・数値・観測日・一致理由を保存。参考例がなければ基本形式。
- 既存予約を勝手に変更しない。通常60分間隔と昼2枠特例、ユーザーが個別に認めた当日20〜30分間隔などを分ける。季節・用途・重複回避の特例も維持。

**重要**：`main`ブランチには実行用最新コードが揃っていない。新しい投稿は現在の運用ブランチ・台帳・Workflowを確認して扱い、ブランチの取り違えを防止する。

## 安全性
`scripts/buffer_reserve_daily.py`が新規Threads親画像2枚と返信1件を検証して送信する。`tests/test_threads_parent_reply.py`は追加した2画像の順序／欠落検査を**Bufferへの実投稿なし**で実施する。GitHubテスト成功は実際のBuffer予約成功ではない。

## 2026-10-28 運用切替：Chatのみ／Work利用禁止（最新）
- 自動準備は **Chatモードの22:40タスク**。Work／Cloud Browser／Codexへの自動引き継ぎは禁止。必要なログインは利用者のいる夜間に確認し、不可なら未確認として安全停止する。通常Chatの外部操作が利用できない場合は手動実行を求め、Workへ代行しない。
- 既存の `data/line-observations` / `data/line-optimization`、台帳、公式情報を再利用。新規調査は変更分のみ。LINEと楽天を通じ外部人気投稿の追加確認は**合計最大2件／日**（LINE優先1件）、通常日の再巡回はしない。24時間経過投稿の差分が無ければ `keep_baseline` を完了扱いにする。
- Chatの作業は候補選定・事実照合・投稿原稿と翌日リクエスト作成まで。**失敗時のGitHubコード修正・テスト繰り返し・自動再予約は禁止**。一回のGitHub本番起動後はBufferのID・本文・画像・日時を必要な範囲で照合し、未予約を明記して終了する。
- LINEの実行コードは運用ブランチに維持。**デフォルトブランチmainの `.github/workflows/line-nightly-reservation.yml` に23:00 JSTのcronを設置**し、運用ブランチをcheckoutして実行する。Chatは22:40に翌日分 `requests/daily-YYYY-MM-DD.json` と承認済み `operations/execute-daily.json` を用意するだけ。実行ファイル更新によるpush自動予約は停止済み。対象日・承認・リクエストが揃わなければGitHubはBufferを呼ばず安全にスキップする。GitHub cronが遅延し得ることを前提に、readbackで実予約を確認する。
- エラー時は**対象の再送なし・理由記録・通知**で終了。ユーザーが明示的に承認するまで再実行やコード修正をしない。Bufferの429や重複防止ルールは維持。
- GitHub Actionsの実行時間は1本20分上限。GitHub Actions自身の実行時間はChatGPT Workの5時間枠には算入されないが、Work操作で監視させない。

## Threads人気投稿分析データの毎日反映（2026-10-29）
- 実測投稿と再利用する文章パターンの参照先：[data/threads-viral-research/README.md](data/threads-viral-research/README.md)／[observations.json](data/threads-viral-research/observations.json)。現在の初期データは空であり、数値を作らない。
- **毎晩22:40の通常Chat**が最初に保存データを読み、関連性・根拠・人気（表示1,000以上またはいいね100以上）を確認し、必要に応じて冒頭フックや展開を**独自原稿に**反映。理由と参照URLを残す。例がなければ既存の基本形式を維持。既存予約は変更しない。
- **Workによるログイン済みThreads調査は単発・手動のみ**。残量が0%の間はWorkを起動しない。事前候補URL最大2件、Workは数値確認だけ、調査結果はChatがGitHubへ保存。投稿予約・GitHubコード修正はWorkにさせない。
- 単発調査の共通手順：[operations/THREADS_ONE_SHOT_RESEARCH.md](operations/THREADS_ONE_SHOT_RESEARCH.md)。
