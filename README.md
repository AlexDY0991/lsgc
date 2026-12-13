# 丽尚国潮 2026 大事记《马到成功 扬帆起航》

公众号长图 SVG 动画稿（v9：年终特辑两页开头，读者滑到小船时起航，每站放完停 3 秒，往下滑 / 点一下继续，不碰也会按时间表自己走；结尾寄语 + 九枚喜印）。

## 目录
- `dist/v9/`：最新交付内容（v9 = v8 + 客户的“年终特辑”两页开头（封面 + 序言，序言照原文）、全部排版文字换成汇迹正楷、结尾寄语（初稿）+ 九枚喜印依次盖下 + 「让世界听见东方之潮」与标志收尾；节奏改为触摸起航：每站的触摸区在本站放完 + 3 秒前一直盖在下一站上面，`touchstart` / `click` / 保底时间表（35 s 首发）三选先到。图片 73 张，需新建“图床 v9”草稿重新登记。第 1 页底图 `assets/v9/p1_base.png` 是即梦按客户原图构图重绘的长卷风格版（2 张候选在 `assets/v9/gen_p1_274612/`，记录见 `notes/v9_gen.json`）；删掉它则退回客户原图调色版）。
- `dist/v8/`：上一版（v8 = v7 改为自动播放：打开 2 秒后出发，每站文字和动画放完再停 3 秒自动去下一站，结尾大船自动扬帆，全程约 85 秒；点击仍可提前；去掉「点我·下一站」，封面提示改为「跟随小船 · 开启 2026 航程 / 请慢慢往下滑」。图片 60 张：比 v7 少 boat_tag、cover_tip，多 cover_auto）。
- `dist/v7/`：v7 = v6 +「点我·下一站」只在等待点击时出现；图片与 v6 完全相同。
- `dist/v6/`：v6 = v5 + 城市地标。`操作步骤.txt` 说明怎么登记图床、插入正文；`预览_可直接打开.html` 双击即可预览；`动效演示_v6.mp4` 是点击演示。
  交付用的 zip 就是把 `dist/v9/` 去掉 `preview.html`、`_sample.wechat.html`、mp4 后打包（zip 本身不入库）。
- `dist/v5/`：上一版。
- `dist/地标一览_v6.jpg`、`dist/对比_v5vsv6.jpg`：地标特写和逐站对比。
- `content/`：卡片文字（`cards.json`，照客户原文转录，不改写）、SVG 模板。
- `build/`：生成脚本（Python 3 + numpy / Pillow / scipy / opencv-python-headless）。
- `assets/`：选用的背景分块原图、印章 / 奖状素材、地标抠图（`assets/landmarks/cut/`，即梦生成，记录见 `notes/landmarks.json`）、字体（v9 起：汇迹正楷 CooperZhengKai 2.001，SIL OFL 1.1，见 `assets/fonts/CooperZhengKai_OFL.txt`；v8 及以前：Noto Serif SC，OFL，见 `assets/fonts/OFL.txt`）、v9 开头与结尾的文字图（`assets/v9/`）。
- `inbox_open2_*/`：客户上传的开头两页原稿（不入库；`build/v9_text.py`、`build/v9_open.py` 从这里读）。
- `recover_v4_zip/`：v4 交付包原件（v5 以它为底重建）。

## 重新生成
```
python3 build/v5_bg.py      # 去掉旧卡片的干净背景 -> work/
python3 build/v5_cards.py   # 文字卡
python3 build/v5_cert.py    # 奖状
python3 build/v5_landmarks.py  # 地标合成 + 中山桥浮层
python3 build/v8_hint.py    # v8 封面提示（v9 起由 v9_text.py 生成）
python3 build/v5_build.py   # v8：合成背景 + 模板 + 打包到 dist/v8（卡片 / 奖状脚本已换汇迹正楷，重跑得到的是新字体）
python3 build/v9_text.py    # v9 文字图：年终特辑 / 让世界听见东方之潮 / 标志（取自客户稿）、序言、提示条、结尾寄语、2027
python3 build/v9_build.py   # v9：开头两页 + 平移旧长卷 + 结尾寄语 + 触摸起航时间表，打包到 dist/v9
python3 build/v9_gen.py p1  # 即梦重绘第 1 页底图（扣 12 积分；已跑过，结果在 assets/v9/gen_p1_274612/）
python3 build/v6_sheets.py  # 地标一览 / 对比图
```
`work/` 是中间文件，不入库。
