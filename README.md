# 丽尚国潮 2026 大事记《马到成功 扬帆起航》

公众号长图 SVG 互动稿（点一下船走一站）。

## 目录
- `dist/丽尚大事记_v5_公众号包.zip`：最新交付包（同 `dist/v5/`），里面的 `操作步骤.txt` 说明怎么登记图床、插入正文。
- `dist/v5/预览_可直接打开.html`：本地预览，双击即可。
- `content/`：卡片文字（`cards.json`，照客户原文转录，不改写）、SVG 模板。
- `build/`：生成脚本（Python 3 + numpy / Pillow / scipy / opencv-python-headless）。
- `assets/`：选用的背景分块原图、印章 / 奖状 / 地标素材、字体（Noto Serif SC，OFL 授权，见 `assets/fonts/OFL.txt`）。
- `recover_v4_zip/`：v4 交付包原件（v5 以它为底重建）。

## 重新生成
```
python3 build/v5_bg.py      # 去掉旧卡片的干净背景 -> work/
python3 build/v5_cards.py   # 文字卡
python3 build/v5_cert.py    # 奖状
python3 build/v5_build.py   # 合成背景 + 模板 + 打包到 dist/v5
```
`work/` 是中间文件，不入库。
