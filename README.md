<div align="center">

<img src="./docs/images/header.png" alt="header">

# Long Momiage Mono
*Momiages got extended...*

Experimental project based on Momiage Mono

</div>

## 概要

Long Momiage Mono は、[Momiage Mono](https://github.com/kb10uy/MomiageMono) の思想を継承しつつ新しい合成元と便利な機能を追加したフォントです。
kb10uy 自身にとっての「最強の日本語コーディングフォント」を目指して設計されています。

合成元は [Monaspace](https://github.com/githubnext/monaspace), [JuliaMono](https://github.com/cormullion/juliamono), [源ノ角ゴシック](https://github.com/adobe-fonts/source-han-sans), [源ノ明朝](https://github.com/adobe-fonts/source-han-serif), [Stick](https://github.com/fontworks-fonts/Stick), [Zen Maru Gothic](https://github.com/googlefonts/zen-marugothic), [Nerd Fonts (Patcher)](https://github.com/ryanoasis/nerd-fonts) です。この順にグリフを追加し、全体のバランスを調整しています。また、合成元のフォントの機能は可能な限り維持しています。

## 特長

### Monaspace の 5 つのスタイルを継承

![Fluorine, Chlorine, Bromine, Iodine, Astatine のサンプル文と字形の比較](./docs/images/variants.png)

Monaspace は 5 つのスタイルがあるので、それぞれを合成元に選んだサブファミリーをビルドしています。

サブファミリー名として貴ガス元素 Neon, Argon, Krypton, Xenon, Radon に対応するように、ハロゲン元素からとって Fluorine, Chlorine, Bromine, Iodine, Astatine という名前を設定しています。これは Monaspace の Reserved Name を回避する必要があるためです。

和文も欧文のスタイルに合わせてサブファミリーごとに選んでいます。

| サブファミリー | 和文 |
|---|---|
| Fluorine, Chlorine | 源ノ角ゴシック |
| Bromine | Stick (Regular は線を細く、Bold は太く加工) |
| Iodine | 源ノ明朝 |
| Astatine | Zen Maru Gothic |

各和文フォントに収録されていない文字は源ノ角ゴシックで補っているため、収録文字は全サブファミリーで同じです。ただし Bromine と Astatine では、JIS 第 2 水準より外の漢字などが源ノ角ゴシックの字形になります。

### JuliaMono からさらに多くの Unicode 記号

![Lean 4 の証明コードと、JuliaMono 由来の 𝒫・𝒬・𝒮・⟹ の字形およびコードポイント](./docs/images/highlight-lean.png)

Monaspace には含まれていない文字や記号は JuliaMono から合成することでカバー率を確保しています。

Long Momiage Mono の一番の主張点はここで、kb10uy が Lean を書くときにグリフが網羅されているフォントが欲しかったからという理由で急遽開発されました。

### 紛らわしい日本語の文字を一部区別

![ひらがな「へ」とカタカナ「ヘ」、漢数字「一」と長音符「ー」、波ダッシュと全角チルダ、全角スペースを標準表示と機能オンで比較](./docs/images/highlight-japanese.png)

後述の Font Feature により、日本語特有の紛らわしいグリフを区別しやすくすることが可能です。

### Momiage Mono から受け継がれている思想

- 和文の上端をはみ出させることにより欧文グリフの比率の維持と等ピッチ化を達成する
- `East_Asian_Width: A` は半角に統一する


## 合成元からオミットされている機能

合成元フォントのうち、主に技術的な制約により意図的にオミットされている機能です。

### Variable Weights

JuliaMono は Static Weights なため、Monaspace の Variable Weights の対応は省かれています。別にコンソールでそんな細かくウェイト調整したくなることもないだろうし……

### 和文フォントの IVS

Unicode カバー率を上げようとした代償としてグリフのスロットが上限 65535 個に対して残り 80 個未満となってしまっているため、和文フォントの異体字 (IVS) はオミットされています。


## Font Feature

Long Momiage Mono は合成元の OpenType Font Feature を継承しており、一部のグリフの差分を選択することができます。詳細は [Monaspace の README](https://github.com/githubnext/monaspace#coding-ligatures) を参照してください。

### Monaspace 由来

![Monaspace 由来のリガチャと代替字形の比較](./docs/images/features-monaspace.png)

Monaspace と同じタグを引き継いでおり、Long Momiage Mono では `liga` に `ss01` 〜 `ss10` のリガチャも含まれます。
合成元のタグは [Monaspace 1.400 の README](https://github.com/githubnext/monaspace/tree/v1.400#coding-ligatures) を参照してください。

| タグ | 対象・効果 |
|---|---|
| `calt` | Texture Healing。前後の文字に合わせて字形や間隔を調整（例 `mip`、`Wiii`） |
| `liga` | 繰り返し記号の間隔調整（`///` など）と `ss01`〜`ss10` の合字 |
| `ss01` | 等号や不等号の組み合わせ（`!=`、`===` など） |
| `ss02` | 大小比較（`<=`、`>=`） |
| `ss03` | 矢印（`->`、`~>` など） |
| `ss04` | マークアップのタグ記号（`</`、`/>` など） |
| `ss05` | F# で使う演算子（`\|>`、`<\|` など） |
| `ss06` | 同じ記号の連続（`###`、`&&` など） |
| `ss07` | コロンを含む記号（`::`、`=:=` など） |
| `ss08` | ピリオドを含む記号（`..=`、`.-` など） |
| `ss09` | 山括弧や等号の組み合わせ（`<=>`、`>>` など） |
| `ss10` | 括弧を含む記号（`#[`、`#(` など） |

| タグ | 対象・効果 |
|---|---|
| `cv01` | `0` の代替字形。`1` は中が空、`2` は斜線、`3` は逆向きの斜線、`4` は切り抜きの斜線 |
| `cv02` | セリフのない `1` |
| `cv10` | `l`、`i` の代替字形（Fluorine、Chlorine、Iodine、Astatine） |
| `cv11` | `j`、`f`、`r`、`t` の代替字形（Fluorine、Chlorine。対象文字は書体によって異なる） |
| `cv12` | ブルガリア語のキリル文字向け代替字形 |
| `cv13` | セルビア語のキリル文字向け代替字形 |
| `cv30` | 上寄りのアスタリスク |
| `cv31` | 6 本腕のアスタリスク |
| `cv32` | `≤`、`≥` などの下線を斜めにする |
| `cv33` | `∊`、`○`、`□` の代替字形 |
| `cv60` | `<=` を `=>` に対応する左向き矢印で表示 |
| `cv61` | `[]` を閉じた四角形で表示 |
| `cv62` | `@_` の合字 |


### JuliaMono 由来

![JuliaMono 由来の代替字形の比較](./docs/images/features-juliamono.png)

JuliaMono のものは機能的に引き継がれていますが、Monaspace とのタグの衝突を回避するため独自タグに移動しています。
詳しくは [JuliaMono のページ](https://juliamono.netlify.app/#stylistic_sets) を参照してください。

Stylesets:

| タグ | JuliaMono | 対象・効果 |
|---|---|---|
| `JSSA` | `ss01` | g |
| `JSSB` | `ss02` | @ |
| `JSSC` | `ss03` | J, j |
| `JSSD` | `ss04` | 0 |
| `JSSE` | `ss05` | * |
| `JSSF` | `ss06` | a |
| `JSSG` | `ss07` | ` (サイズ) |
| `JSSH` | `ss08` | `->`, `=>` |
| `JSSI` | `ss09` | f |
| `JSSJ` | `ss10` | r |
| `JSSK` | `ss11` | ` (細さ) |
| `JSSL` | `ss12` | 連続イコール `====` |
| `JSSM` | `ss13` | HTML コメント `<!--` |
| `JSSN` | `ss14` | 2 連続イコール `==` |
| `JSSO` | `ss15` | 数学用筆記体 (𝒜 / Roundhand) |
| `JSSP` | `ss16` | カッコのサイズ |
| `JSSQ` | `ss17` | 点字の表示 |
| `JSSR` | `ss18` | 数学用筆記体 (𝒜 / Ballpoint) |
| `JSSS` | `ss19` | カーニング |
| `JSST` | `ss20` | Julia 用 (`(_)` など) |

Character Variants:

| タグ | JuliaMono | 対象・効果 |
|---|---|---|
| `JCVA` | `cv01` | 3 |
| `JCVB` | `cv02` | 7 |
| `JCVC` | `cv03` | ASCII チルダ |
| `JCVD` | `cv04` | 小文字の l |
| `JCVE` | `cv05` | `<=`、`>=` |
| `JCVF` | `cv06` | 小文字の i |
| `JCVG` | `cv07` | コンマ |

### Long Momiage Mono 独自

![LSPC、LKAN、LHAN、LWAV をタグなしの状態とファミリーごとに比較。全角スペース、仮名と長音符、漢字、全角チルダを区別しやすくする](./docs/images/features-japanese.png)

一部の日本語関連のグリフを区別しやすくするため Character Variant が追加されています。こちらも独自タグで制御できます。

| タグ | 表示の変化 |
|---|---|
| `LSPC` | 全角スペース(U+3000)の可視化 |
| `LKAN` | カタカナ「ヘ・ベ・ペ」の頂点を鋭角にして左端に短い縦棒を付ける。長音符「ー」の左端にも短い縦棒を付ける (Bromine, Iodine, Astatine では元の字形を保ったまま左端に縦棒だけを付ける) |
| `LHAN` | 漢字とカタカナの区別化。漢字「一・二・工」の横画の右端に明朝体風のうろこを付与する (Iodine は元から明朝体のうろこがあるため、この機能はありません) |
| `LWAV` | 全角チルダ(U+FF5E)と波ダッシュ(U+301C)の区別化。前者を上部に配置する |


## インストール

[Releases](https://github.com/kb10uy/LongMomiageMono/releases) から最新版のアーカイブをダウンロードし、同梱されている TTF ファイルのうち必要なものを選択してインストールしてください。でも全部入れちゃっていいと思います。


## ビルド

このフォントは FontForge などを Python から操作してビルドされています。詳細は [BUILD.md](docs/BUILD.md) を参照してください。


## ライセンス

再配布の際は著作権表示とライセンス本文を同梱してください。

### 合成フォント

合成フォントは [SIL Open Font License 1.1](OFL.txt) でライセンスされています。なお Long Momiage Mono 自身は Reserved Name を持ちませんが、合成元のフォントからは継承しているので注意してください。

- [Codicons](https://github.com/microsoft/vscode-codicons) と [Font Awesome](https://fontawesome.com/) のアイコンは [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) です
- [Material Design Icons](https://github.com/Templarian/MaterialDesign-Font) の出典は Pictogrammers です
- [Font Logos 1.3.0](https://github.com/lukas-w/font-logos) は Lukas W によるものです
- その他のアイコンについては [Nerd Fonts の README](https://github.com/ryanoasis/nerd-fonts/blob/v3.5.1/src/glyphs/README.md) と各セットの同梱資料を参照してください

### 合成スクリプト

合成スクリプトは [Apache License 2.0](LICENSE) でライセンスされています。
