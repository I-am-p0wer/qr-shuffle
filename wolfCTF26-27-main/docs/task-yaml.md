# 問題設定

[共通設定](../config.yml)でジャンル、難易度、フラグの既定値、配点を管理します。[設定例](../crypto/superot/task.yml)を参照してください。

- name は表示名、canonicalName はディレクトリ名、category は親ディレクトリ名です。
- authors と tags はリストです。difficulty は共通設定の一覧から選びます。
- status は draft、testing、ready、published のいずれかです。ready と published では authors、英語の description、日本語の descriptionJa が必須です。
- scoring は変更する項目だけ記載します。例えば `scoring: {initial: 1000}` で初期点だけを変更します。

## フラグ

動的フラグはチームと問題の組ごとに CTFd が発行する想定です。作問者は置換位置を1か所指定します。length は置換部分の文字数です。prefix は新規作成時に使います。

```yaml
flag:
  type: dynamic
  template: "wolf{example_{{dynamic}}}"
  length: 16
```

固定フラグにする場合は flag 全体を置き換えます。

```yaml
flag:
  type: static
  value: "wolf{example}"
```

attachment.dynamic は配布物自体がチームごとに変わる場合だけ true にします。固定配布から変更する場合は、追跡済みの出力を Git の管理対象から外し、問題直下の .gitignore に `/distfiles/` を記載します。
