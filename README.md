# 丽尚国潮 2026 大事记《马到成功 扬帆起航》

公众号长图 SVG 互动稿（点一下船走一站）。

## 目录
- `dist/v7/`：最新交付内容（v7 = v6 +「点我·下一站」只在等待点击时出现；图片与 v6 完全相同）。
- `dist/v6/`：v6 = v5 + 城市地标。`操作步骤.txt` 说明怎么登记图床、插入正文；`预览_可直接打开.html` 双击即可预览；`动效演示_v6.mp4` 是点击演示。
  交付用的 zip 就是把 `dist/v7/` 去掉 `preview.html`、`_sample.wechat.html`、mp4 后打包（zip 本身不入库）。
- `dist/v5/`：上一版。
- `dist/地标一览_v6.jpg`、`dist/对比_v5vsv6.jpg`：地标特写和逐站对比。
- `content/`：卡片文字（`cards.json`，照客户原文转录，不改写）、SVG 模板。
- `build/`：生成脚本（Python 3 + numpy / Pillow / scipy / opencv-python-headless）。
- `assets/`：选用的背景分块原图、印章 / 奖状素材、地标抠图（`assets/landmarks/cut/`，即梦生成，记录见 `notes/landmarks.json`）、字体（Noto Serif SC，OFL 授权，见 `assets/fonts/OFL.txt`）。
- `recover_v4_zip/`：v4 交付包原件（v5 以它为底重建）。

## 重新生成
```
python3 build/v5_bg.py      # 去掉旧卡片的干净背景 -> work/
python3 build/v5_cards.py   # 文字卡
python3 build/v5_cert.py    # 奖状
python3 build/v5_landmarks.py  # 地标合成 + 中山桥浮层
python3 build/v5_build.py   # 合成背景 + 模板 + 打包到 dist/v7（版本号见文件里的 VER）
python3 build/v6_sheets.py  # 地标一览 / 对比图
```
`work/` 是中间文件，不入库。
