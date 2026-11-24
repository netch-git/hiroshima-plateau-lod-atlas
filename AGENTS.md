# Hiroshima Drone Sunset Project (Pattern B: Google Flow Only)

## Mission
JR広島駅（新駅ビル minamoa）から県立広島大学（広島キャンパス）までの約3.56 kmを、2026年12月15日16時30分（JST）の夕陽の下で滑空する30秒・1080p高度ドローン空撮風映像を制作する。

## Strict Architectural Constraints (Zero-GCP Policy)
- Google Cloud（GCPプロジェクト作成、Cloud Billing、Vertex AI、Gemini APIキー、Prepayチャージ）は一切使用しない。
- Colab CLIは必ず `--auth=oauth2` をサブコマンドの前に明示し、WSL2 (`~/hiroshima-drone-flow`) 内で実行する。
- 動画生成は Google AI Pro 標準特典の **Google Flow（Omni 1.2 Flash）** のみを使用する。
- 1カットは必ず **10秒以内** とし、Google AI Pro特典の **0クレジットアップスケール** を適用する（Draft: 360p → 720pアップスケール、Production: 720p → 1080pアップスケール）。

## Fixed Spatial & Solar Parameters
- **Origin (JR Hiroshima Station / minamoa)**: Lat 34.39772, Lon 132.47542 / EPSG:6671 X(N)=-177702.8m, Y(E)=28387.7m
- **Destination (Prefectural Univ. of Hiroshima)**: Lat 34.36623, Lon 132.46824 / Local Blender X(E)=-649.8m, Y(N)=-3494.8m
- **Target JIS 3rd-order Meshes (28 cells inside 513243)**: `51324326..51324389` (rows r=2..8, cols w=6..9)
- **Solar Position (2026-12-15 16:30 JST)**: Apparent Altitude = 4.91 deg, Azimuth = 237.51 deg (Front-right +47.0 deg relative to bearing 190.6 deg)
- **Flight Plan**: 3 cuts × 10s (Cut1: 120m→180m, Cut2: 180m→220m over Hijiyama 71.1m, Cut3: 200m→110m)

## Mandatory Licensing & Attribution
最終成果物（動画末尾のエンドカードまたは概要欄）には必ず以下を記載する：
- 国土交通省「3D都市モデル（Project PLATEAU）広島市（2024年度）」（CC BY 4.0）加工
- 国土地理院（地理院タイル：標高タイル・全国最新写真（シームレス））加工
- 広島県DoboXオープンデータ加工（併用時のみ、個別ライセンス表記を事前確認）
- 公的オープンデータをもとに3D構築およびAI映像化を行ったシミュレーション映像である旨の注記（SynthID電子透かし自動付与）
