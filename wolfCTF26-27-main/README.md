# wolfCTF26-27

## 作問を始める

Go 1.23 以上を使い、リポジトリ直下で実行します。

```sh
go build -o wolf ./cmd/wolf
./wolf new misc example --attachment
./wolf validate
```

問題は `<ジャンル>/<問題名>/` に置きます。既存の `crypto/superot/` には共通部分だけを用意しています。

- [作問手順とCLI](docs/cli.md)
- [問題設定とフラグ](docs/task-yaml.md)
- [CTFd連携の暫定仕様](docs/ctfd-api.md)
