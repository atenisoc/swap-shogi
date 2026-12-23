# swap-shogi — 将棋の先手有利をどう緩和するか

**解説記事（note 連載）**
1. [将棋の先手有利をどう緩和するか①〜先後選択ルール（パイルール）で5割に近づける〜](https://note.com/long_jacana2392/n/nec8e8d4b3a49)
2. [将棋の先手有利をどう緩和するか②〜先後選択ルールは「延命」にすぎない？〜](https://note.com/long_jacana2392/n/nbe3c4159b211)
3. [将棋の先手有利をどう緩和するか③〜次の段階は初期配置の変更〜](https://note.com/long_jacana2392/n/n137e07327474)

English summary: [README.en.md](README.en.md)

---

将棋AIの進歩で目立つ先手有利を、**「一方が1手指し、もう一方が先手・後手を選ぶ」先後選択ルール（パイルール）**で緩和できるかを、将棋AIの自己対戦で調べた研究リポジトリです。ルール自体は既知です。特に、通常の初期局面で初手を指して先後を選ぶ形は、将棋AI大会「[電竜戦さくらパイルール2023](http://blog.computer-shogi.org/denryu-sen_sakura_pie_2023_calling_for_entries/)」で実施され、大会前には初手30通りの評価値分析（[48's diary](https://bleu48.hatenablog.com/entry/2023/04/18/214759)）も公開されています。本リポジトリは、その初手30通りを**評価値ではなく自己対局の実戦勝率で**測ったデータと再現コードを提供します。

## 結果の要点

通常の初期局面で、調整者が先手の初手を指し、選択者が先後を選ぶ「パイルール将棋」について、初手30通りそれぞれを将棋AI同士で1,000局ずつ対局させました（計30,000局、同じ手順の重複を除き22,610局）。

![初手30通りの実戦勝率](results/figures/pie_all_firstmoves.png)

- ふつうの初手（▲2六歩・▲7六歩）では先手が約6割を得た（0.62・0.58）。
- **5割と区別できない初手は8手**: ▲6八玉・▲5八玉・▲3六歩・▲5八金右・▲4六歩・▲3八銀・▲9六歩・▲1六歩（0.47〜0.53）。互角の初手は1つに絞られず、複数残る。
- はっきり後手有利になった初手は16手（▲8六歩 0.32、振り飛車の各手、端の香上がりなど）。
- 評価値と実戦勝率の順位相関は0.73。大まかには合うが、5割付近の手の選別には実戦結果が要る（例: ▲5六歩は評価値−84cpで実戦0.55）。
- 全対局の生ログ（`results/pie_firstmove_pod.jsonl.gz`）と集計コードを同梱しています。

最初に試した「ランダム駒組みのあと後手が1手で調整する」原案は、後手が最善手を指しても先手有利が残る局面が過半数で、そのままでは機能しませんでした（1手の調整は指す側を不利にすることしかできないため）。

詳細: [docs/results.md](docs/results.md)

## 文書

| ファイル | 内容 |
|---|---|
| [docs/related-work.md](docs/related-work.md) | 先行研究・類似ルールの整理 |
| [docs/rules.md](docs/rules.md) | ルール仕様（原案 v0.1、手番側調整 v0.2、パイルール将棋 P0、3層方式 P2） |
| [docs/theory.md](docs/theory.md) | 理論・定式化（調整者 0.5−δ／選択者 0.5+δ、調整できる向き） |
| [docs/methodology.md](docs/methodology.md) | 実験方法と再現手順 |
| [docs/results.md](docs/results.md) | 実験結果 |
| [docs/limitations.md](docs/limitations.md) | 限界と課題 |
| [docs/plan.md](docs/plan.md) | 今後の実験計画 |

## 構成

```
src/swapshogi/   研究コード（USIエンジン接続・局面生成・形勢調整・自己対局・統計）
experiments/     実験・集計スクリプト
tools/           評価関数ファイルの取り出しツール
results/         集計表（CSV/Markdown）と図
tests/           単体テスト（エンジン不要のモックを含む）
```

## 再現

```bash
pip install -r requirements.txt
python -m pytest tests
# エンジンと評価関数の準備、各実験の実行手順は docs/methodology.md
```

## エンジンと評価関数（同梱していません）

| | 版 | 入手先 |
|---|---|---|
| やねうら王（GPLv3） | NNUE版 9.96git（GitHub master c779cd8 をビルド） | https://github.com/yaneurao/YaneuraOu |
| 水匠5 評価関数 | nn.bin、md5 `ac493583e40fd03d5143ce72eae79002` | https://github.com/mizar/YaneuraOu/releases/download/resource/suisho5_20211123.halfkp.nnue.cpp.gz（`tools/extract_nn_from_cpp.py` で nn.bin に変換） |

評価関数の利用・再配布の条件は各配布元で確認してください。

## ライセンス

MIT License（[LICENSE](LICENSE)）。エンジン本体・評価関数は含まず、外部プログラムとして呼び出すだけです。
