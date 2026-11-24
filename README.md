# Hiroshima PLATEAU 2024 — LOD2 & LOD1 Coverage Atlas & Drone Flow

[![Cloudflare Deployment](https://img.shields.io/badge/Cloudflare-Live_Demo-F38020?logo=cloudflare&logoColor=white)](https://hiroshima-plateau-lod-atlas.ky-netch.workers.dev)
[![Google Colab](https://img.shields.io/badge/Google_Colab-Gate_1_Pipeline-F9AB00?logo=googlecolab&logoColor=white)](https://colab.research.google.com/github/netch-git/hiroshima-plateau-lod-atlas/blob/main/hiroshima_gate1_pipeline.ipynb)
[![Project PLATEAU](https://img.shields.io/badge/Project_PLATEAU-2024_CityGML-005BAC)](https://www.geospatial.jp/ckan/dataset/plateau-34100-hiroshima-shi-2024)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

国土交通省 **Project PLATEAU 広島市（2024年度）** 3D都市モデルの全412メッシュ実測インデックスに基づき、**LOD2 外壁テクスチャ完全対応エリア（11メッシュ）** および LOD1 エリアを可視化・検証する Web アトラス、ならびに Blender 5.2.4 LTS による夕暮れドローン空撮キーフレーム生成パイプライン（Google Colab）の統合リポジトリです。

---

## 🏛️ Live Web Atlas

- **URL**: [https://hiroshima-plateau-lod-atlas.ky-netch.workers.dev](https://hiroshima-plateau-lod-atlas.ky-netch.workers.dev)
- **デザイン**: スイスモダン・ノートブック × モダンブルータリズム（美術館図録スタイル）
- **機能**:
  - 国土地理院タイル切替（淡色地図 / 標準地図 / 全国最新写真）
  - 全412メッシュの LOD2（外壁テクスチャ付き・11メッシュ）/ LOD1（形状のみ・401メッシュ）色分け表示
  - 地図クリックによる A（始点）→ B（終点）ルート作成 ＆ バッファ幅に応じた LOD2 カバー率（%）リアルタイム算出
  - Colab `Step 0` パラメータ設定コードの自動生成・クリップボードコピー

---

## 🚁 Google Colab Pipeline (`hiroshima_gate1_pipeline.ipynb`)

Zero-GCP / Google AI Pro 環境（T4 / L4 GPU）で実行可能なスタンドアローン・ノートブックです。

- **Google Drive 3階層フルキャッシュ**:
  - `raw/`: PLATEAU 2024 広島市 CityGML ZIP（約1.2 GB）
  - `tools/`: Blender 5.2.4 LTS, `nusamai v0.1.14` バイナリ
  - `routes/<route_id>/`: ルート別変換済み OBJ、外壁テクスチャ、`origin_meta.json`、国土地理院 DEM / オルソ
- **Blender 5.2.4 Cycles GPU レンダリング**:
  - 12月15日 16:30 JST 冬の夕暮れ（Nishita Sky MULTIPLE_SCATTERING, 太陽高度 4.91°, 方位 237.51°）
  - 比治山橋（`51324378_brid`）EPSG:6671 厳密基準点によるテクスチャ層＋LOD1補完層の位置ズレ解消
  - AgX Punchy カラーマネジメント ＆ 28mm シネマレンズ
- **Gate 1 レビュー ＆ 出力**:
  - 6枚キーフレームのインライン表示
  - 選択ルートに特化した Google Flow 正確性最優先プロンプト（`flow_prompts.txt`）の自動生成
  - キーフレーム PNG ＋ プロンプト ＋ カバーマップをまとめた ZIP 自動ダウンロード

---

## 🗺️ 広島市都心部 LOD2 外壁テクスチャ対応メッシュ（11メッシュ）

| メッシュコード | 主要ランドマーク・エリア |
| :--- | :--- |
| `51324366` | 平和記念公園（南）・吉島北・平和大通り西 |
| `51324367` | 八丁堀・紙屋町（南）・大手町・袋町・並木通り |
| `51324368` | 的場町・京橋町・比治山本町（北） |
| `51324369` | 段原・東雲（北） |
| `51324376` | 原爆ドーム・中島町・十日市町 |
| `51324377` | 広島城（南）・基町クレド・紙屋町交差点・本通 |
| `51324378` | **JR広島駅南口**・猿猴橋・駅前大橋・比治山橋 |
| `51324379` | **JR広島駅北口（新幹線口）**・若草町・光町 |
| `51324386` | 白島中町・白島九軒町（西） |
| `51324387` | 広島城天守閣・縮景園・白島東 |
| `51324388` | 東区二葉の里・牛田南 |

---

## 📜 出典表記（ライセンス）

- 国土交通省「3D都市モデル（Project PLATEAU）広島市（2024年度）」（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）を加工して作成
- 国土地理院「地理院タイル（標準地図・淡色地図・全国最新写真（シームレス）・標高タイル）」を加工して利用
