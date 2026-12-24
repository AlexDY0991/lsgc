# 一线跨年 · 丽尚国潮 2026 → 2027

29 秒跨年短片，1920×1080 · 24 fps。画面、动作、配乐、音效全部由代码生成，没有使用任何 AI 生图 / 生视频平台。
小丽与标志来自官方素材（`assets/`），只做分层和动作，不重画脸。

| 时间 | 内容 |
|---|---|
| 0–2.7 s | 2026 马不停蹄 |
| 2.7–8 s | 兰州 · 全城溜鹅（大鹅落在小丽帽子上） |
| 8–12 s | 南京 · 国潮大秀（马戴墨镜走台步） |
| 12–16 s | 杭州 · 乔迁焕新 |
| 16–22 s | 小羊叼住「6」的毛线头，三、二、一 |
| 22–25 s | 线头弹成「7」：2027 羊帆起潮 |
| 25–29 s | 太阳变成丽尚国潮标志 |

```bash
npm install
node tools/render.mjs out/frames --scale 1 --samples 8 --boost 1.75 --workers 3   # 出帧，可断点续跑
tools/build.sh "$PWD/out/frames" out/final.mp4                                     # 配乐 + 编码
```

改字幕：`src/captions.js`；改动作、镜头、配色：`src/film.js`；改配乐：`tools/score.py`。需要 Node、Playwright、ffmpeg、Python（numpy、scipy）。
