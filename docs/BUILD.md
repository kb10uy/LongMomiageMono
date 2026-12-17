# ビルドと配布の手順

ソースツリーのルートで実行します。Linux、Python 3.14、Bash、curl、sha256sum、unzip で動作確認しています。Python の Unicode データを字幅決定に使うため、配布版の再生成には同じ Python バージョンを推奨します。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash scripts/setup.bash
python scripts/generate.py
```

`scripts/setup.bash` は素材を `fonts/` に取得し、SHA-256 を照合してから展開します。照合エラーの場合はファイル名と取得元を確認し、該当ファイルだけを退避して再実行します。メモリが不足する場合は `python scripts/generate.py --jobs 1` で直列実行できます。Stick の Regular と Bold は、`scripts/generate.py` が最初に FreeType で線の太さを調整して `fonts/` に生成します。

## 画像を作る

README の画像と、GitHub リポジトリの Social preview 用の画像は、生成済みの TTF から書き出します。

```sh
python scripts/generate_images.py
```

- README の画像 7 枚は `docs/images/` に、Social preview 用の画像は `docs/social-card.png` に保存します。`docs/images/` の PNG は配布 ZIP にも入るため、字形を変更したときは、書き出したあとに `python scripts/release.py` で ZIP を作り直してください。
- `dist/` 以外の TTF を使うときは `--fonts <ディレクトリ>` を指定します。全ファミリーの Regular と Bold が、配布版と同じファイル名で必要です。
- Social preview は、リポジトリの Settings › General › Social preview から手動でアップロードしてください。

## 配布候補を作る

- `VERSION` をバージョンの基準にします。例として 1.0.0 は OpenType の数値 1.000 に対応します。小数部はマイナー 2 桁、パッチ 1 桁です。
- 通常ビルドでは 20 本の TTF を生成し、検査後に `dist/release/<バージョン>/` に全書体 ZIP、ファミリー別 ZIP 5 個、`SHA256SUMS` を作ります。このディレクトリだけが配布対象です。手元の旧版や試作フォントは含みません。
- ドキュメントだけを変更した場合は、生成済みの TTF に対して `python scripts/release.py` で再検査とパッケージングを実行します。
- 検査では OpenType Sanitizer、FontTools、HarfBuzz を使い、フォント構造、名前、スタイル、文字幅、合字、独自タグ、結合記号、罫線・Powerline の高さを確認します。合成素材を更新するときは、収録文字数やテスト対象も見直してください。Iodine Bold と Bold Italic は 65,460 グリフで上限まで残り 75 枠です。

```sh
(cd "dist/release/$(cat VERSION)" && sha256sum -c SHA256SUMS)
```

公開前に、別環境でのインストール、エディタでの太字・斜体切り替え、README の表示例、ターミナルでの罫線の接続も確認してください。これらのコマンドは外部公開や Git タグの作成を行いません。
