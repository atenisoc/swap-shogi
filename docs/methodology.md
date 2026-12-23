# 実験方法と再現手順

## 1. 実行環境（実験時）

| 項目 | 内容 |
|---|---|
| エンジン | やねうら王 NNUE版（YaneuraOu NNUE 9.96git 64AVX2、GitHub master commit c779cd8 をビルド、g++ 13.3、TARGET_CPU=AVX2） |
| 評価関数 | 水匠5（nn.bin、64,217,066 bytes、md5 `ac493583e40fd03d5143ce72eae79002`） |
| 評価関数の入手元 | https://github.com/mizar/YaneuraOu/releases/download/resource/suisho5_20211123.halfkp.nnue.cpp.gz （C++ソースに埋め込まれた形。`tools/extract_nn_from_cpp.py` で nn.bin に戻す） |
| Python | 3.13、cshogi 1.3、matplotlib |
| 計算資源 | 2コアのクラウド環境（GPUなし） |

エンジン本体と評価関数ファイルはこのリポジトリに含めない。やねうら王は GPLv3。水匠5の再配布条件は各自で確認すること。

## 2. エンジンの準備

```bash
git clone https://github.com/yaneurao/YaneuraOu.git
cd YaneuraOu/source
make -j2 COMPILER=g++ TARGET_CPU=AVX2 YANEURAOU_EDITION=YANEURAOU_ENGINE_NNUE
# -> YaneuraOu-by-gcc

curl -LO https://github.com/mizar/YaneuraOu/releases/download/resource/suisho5_20211123.halfkp.nnue.cpp.gz
python tools/extract_nn_from_cpp.py suisho5_20211123.halfkp.nnue.cpp.gz eval/nn.bin
# -> md5 ac493583e40fd03d5143ce72eae79002
```

エンジンのオプション（`src/swapshogi/engine.py` の `default_options`）: Threads=1, USI_Hash=256, BookFile=no_book, 遅延関連はすべて0。

## 3. 実験A：初手30通りの実戦勝率（パイルール将棋）

1. **初手の評価値**: 各初手の後の局面を 300万ノード（Threads=2）で評価。
   `python experiments/check_first_move_pie.py ENGINE EVALDIR`
2. **自己対戦**: 初手を固定し、2〜7手目は最善−40cp以内の候補から温度25cpで抽選して変化をつけ、以降は同じエンジン同士が1手3万ノードで対局。
   ```bash
   # 1回目: 7手 × 約100局
   python experiments/run_pie_firstmove.py ENGINE EVALDIR results/pie_firstmove.jsonl \
       1g1f,4i4h,7i6h,5i6h,2g2f,7g7f,1i1h 100
   # 2回目: 残り23手 × 約60局
   python experiments/run_pie_firstmove.py ENGINE EVALDIR results/pie_firstmove_all.jsonl \
       6i7h,5i5h,4i5h,3i3h,9g9f,6g6f,3i4h,4g4f,5i4h,4i3h,6i6h,3g3f,5g5f,7i7h,2h3h,2h5h,2h4h,2h6h,9i9h,6i5h,2h7h,2h1h,8g8f 60
   ```
   **主結果（30手×1,000局）** はクラウドの CPU マシンで一括実行した。新しい Linux マシンで次の1行を実行すると、依存のインストール、やねうら王（c779cd8）のビルド、評価関数の取り出しと md5 照合、30手×1,000局の対局までを自動で行う（`experiments/runpod/bootstrap.sh`）。
   ```bash
   bash experiments/runpod/bootstrap.sh 1000 30000   # 1手あたり局数, ノード数
   ```
   実行条件（2026-12-23）: RunPod CPU Pod、Compute-Optimized 8 vCPU（AMD EPYC 9655P）、イメージ runpod/base:3.1.1-ubuntu2404、並列8。30,000局に約4時間、費用約1.2ドル。出力は `results/pie_firstmove_pod.jsonl(.gz)`。
   以下の2回は予備実験（11月、ローカル2コア）。
3. **集計**: 同じ手順（7手目まで）の重複を除き、初手ごとに先手の平均得点と95%信頼区間（正規近似）を出す。
   `python experiments/analyze_pie_all.py` → `results/pie_all_firstmoves.csv / .md`、`results/figures/pie_all_firstmoves.png`

予備実験の所要時間の目安: 2コアで約2.5時間（計2,080局、重複68局を除き2,012局）。

## 4. 実験B：原案 v0.1 の予備実験

| 条件 | 開始局面 | 何を測るか |
|---|---|---|
| A 通常将棋 | 初期局面（最初の6手だけ最善−30cp以内から抽選） | 基準の先後格差 |
| B ランダム駒組みのみ | 21手駒組み後の局面（後手番）からそのまま | ランダム化だけの効果 |
| C ＋後手の最善手 | 後手の最善手（30万ノード）の後 | 調整前の基準 |
| D ＋形勢調整手 | 調整手の後 | 調整手の効果 |
| E 提案方式 | D と同じ局面＋選択者が側を選ぶ | 調整者・選択者の得点（同一エンジン同士では D の読み替え） |
| F AI互角局面のみ | C のうち \|V*−0.5\|≤0.05 の局面 | 生成段階で公平性を保証する方式（選択バイアスあり） |

```bash
python experiments/run_pilot.py --engine ENGINE --evaldir EVALDIR --plies 21 --n 100 --seed0 1000 --games --out results/pilot_p21.jsonl
python experiments/run_pilot.py --engine ENGINE --evaldir EVALDIR --baseline-a 60 --seed0 5000 --out results/pilot_A.jsonl
python experiments/run_pilot.py --engine ENGINE --evaldir EVALDIR --plies 15 --n 50 --seed0 2000 --out results/pilot_p15.jsonl
python experiments/run_pilot.py --engine ENGINE --evaldir EVALDIR --plies 31 --n 50 --seed0 3000 --out results/pilot_p31.jsonl
python experiments/analyze_pilot.py
python experiments/check_mover_side.py ENGINE EVALDIR   # v0.2 の確認（pilot_p21 の20手目で先手に調整させる）
```

探索予算: 駒組み 5万ノード／手（MultiPV 5）、調整は全合法手を3万ノード→0.5に近い6手と最善手を30万ノードで再評価、対局は3万ノード／手。

## 5. 統計の扱い

- 標本の単位は「異なる開始局面」。同じ局面・同じ設定の決定論的な対局を繰り返しても独立標本にならないため、同じ手順は1局に数える。
- 平均得点は引き分けを0.5点とし、95%信頼区間は正規近似。
- 半幅 ±0.05 に約385局、±0.03 に約1,070局が必要（得点の標準偏差0.5として）。

## 6. 再現性についての注意

- 1手ごとのノード数固定・Threads=1 の探索は決定論的だが、エンジンのバージョンが違うと指し手が変わる。
- 初手の評価値（Threads=2）は非決定論的で、実行ごとに数十cp動く。
- 対局ごとの生ログ（JSONL）はリポジトリに含めていない。上の手順で再生成できる。
