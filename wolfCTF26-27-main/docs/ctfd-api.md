# CTFd連携の暫定仕様

改造版CTFdは別リポジトリで実装予定です。標準CTFdではこの登録先を利用できません。

## 非公開登録

対象を ready にし、GitHub の production 環境に変数 CTFD_URL（HTTPSのベースURL）とシークレット CTFD_TOKEN を設定します。main で「CTFdへの非公開登録」を手動実行し、問題のパスを指定します。ローカルでは同名の環境変数を設定し、`./wolf deploy misc/puzzle` を実行します。

- PUT /api/v1/wolf/drafts/{category}/{canonicalName}
- 認証ヘッダーは `Authorization: Token <token>`
- 本文は application/zip。直下に config.yml と task.yml を置き、固定配布物だけを distfiles/ 以下に収録します。隠しファイルは除外します。
- サーバーは共通設定に問題設定を上書きし、非公開の下書きを作成または更新します。成功時に 2xx を返します。公開操作は別途行います。

## 未実装の連携

チーム別フラグの発行・検証、動的配布物の生成、サービスの起動は別途実装が必要です。現在の登録処理では生成元、生成スクリプト、サービス本体、想定解を送信しません。
