# 丽尚国潮 2026 大事记《马到成功 扬帆起航》

公众号长图 SVG 动画稿（v8 起自动播放：船自己一站一站开，点一下可以提前出发）。

## 目录
- `dist/v8/`：最新交付内容（v8 = v7 改为自动播放：打开 2 秒后出发，每站文字和动画放完再停 3 秒自动去下一站，结尾大船自动扬帆，全程约 85 秒；点击仍可提前；去掉「点我·下一站」，封面提示改为「跟随小船 · 开启 2026 航程 / 请慢慢往下滑」。图片 60 张：比 v7 少 boat_tag、cover_tip，多 cover_auto）。
- `dist/v7/`：v7 = v6 +「点我·下一站」只在等待点击时出现；图片与 v6 完全相同。
- `dist/v6/`：v6 = v5 + 城市地标。`操作步骤.txt` 说明怎么登记图床、插入正文；`预览_可直接打开.html` 双击即可预览；`动效演示_v6.mp4` 是点击演示。
  交付用的 zip 就是把 `dist/v8/` 去掉 `preview.html`、`_sample.wechat.html`、mp4 后打包（zip 本身不入库）。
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
python3 build/v8_hint.py    # 封面提示「跟随小船 · 开启 2026 航程 / 请慢慢往下滑」
python3 build/v5_build.py   # 合成背景 + 模板 + 打包到 dist/v8（版本号见文件里的 VER；自动播放的时间表见 autoplay()）
python3 build/v6_sheets.py  # 地标一览 / 对比图
```
`work/` 是中间文件，不入库。
