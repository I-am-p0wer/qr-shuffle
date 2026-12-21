# 作問手順とCLI

## 問題を作る

次の例から目的に合うものを選びます。問題名には英小文字、数字、ハイフン、アンダースコアが使えます。先頭は英小文字か数字にします。

```sh
./wolf new osint example
./wolf new web portal --remote
./wolf new misc puzzle --attachment
./wolf new crypto sample --dynamic-attachment
./wolf new misc combined --remote --attachment
```

空でないディレクトリには生成しません。既存の問題に形式を追加するときは、対応するテンプレートの中身をコピーし、task.yml の enabled を true にします。

| テンプレート | 用途 |
| --- | --- |
| base | task.yml と solution/README.md。想定解のコードや実行環境は必要に応じて追加 |
| remote | challenge/ に問題本体を置き、compose.yml にサービスを定義 |
| attachment | rawdistfiles/ に生成元を置き、gen.sh で distfiles/ を生成 |

## 配布物を確認する

`./wolf build misc/puzzle` は問題ディレクトリで gen.sh を実行します。初期状態では生成元をそのままコピーします。以前の出力は残るため、登録前に中身を確認します。固定配布物は Git に追加します。動的配布物は生成処理を個別に実装し、出力を Git の対象外にします。

## 検証する

`./wolf validate` は全問題、`./wolf test misc/puzzle` は指定問題の設定と必要ファイルを確認します。サービスの起動や想定解の実行は含みません。`./wolf validate misc/puzzle --release` で日英の問題文と作問者を事前に確認できます。

PR と main への push では自動検証だけを行います。CLI 自体の動作確認には `sh scripts/test.sh` を使います。
