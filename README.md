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
