# 丽尚国潮 2027 年会

## 1. 年会开场片「丽耀山河 · 羊载鸿猷」（60 秒，纯代码）

- 成片：`out/lsgc_gala2027_opener_v001.mp4`（1920×1080，30 fps，H.264 High BT.709，AAC 48 kHz，−14 LUFS）
- 分镜脚本：`film/scenario.md`
- 画面：`film/index.html` + `film/film.js`，Canvas 逐帧绘制。`window.__seek(t)` 是 t 的纯函数。
- 时间轴：`film/events.js`。画面和配乐共用这一份时间轴（120 BPM）。
- 主题书法：`film/kv_title.js`，由 `tools/vectorize_kv.py` 从年会邀请函上描摹而来。仓库只保存这 8 个字的矢量，不存邀请函原图。
- 配乐：`tools/score.py` 合成，`tools/master_audio.py` 做响度母带，结果是 `audio/score_master.wav`。
- 照片：`film/img/` 下四张，取自仓库里的《丽尚国潮大事记》。
- 结尾主视觉：`film/img/kv_final.jpg` 是公司提供的横版主视觉。`tools/kv_layers.py` 把它拆成底图、8 个书法字、副标题、HAPPY NEW YEAR 和标识几层（`film/img/kv_*`、`kvt_*`，位置写在 `film/kv_layers.js`），结尾按拍点逐层拼回。从 58 秒起直接显示原图。
- **片中数据都取自大事记草稿，上屏前需要公司确认。**

重新出片：

```bash
./tools/fetch_film_fonts.sh                                   # 只有改了片中文字才需要
python3 tools/kv_layers.py <横版主视觉.png> film               # 只有换了主视觉才需要（需要 opencv-python-headless）
python3 tools/score.py film/events.js audio/score_raw.wav
python3 tools/master_audio.py audio/score_raw.wav audio/score_master.wav
node <higgsfield-motion>/scripts/capture.mjs film/index.html <frames_dir> --mb 6 --mb-max 16 --workers 4 --clean
ffmpeg -framerate 30 -i <frames_dir>/f_%05d.png -i audio/score_master.wav \
  -vf "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p" \
  -c:v libx264 -preset slow -crf 17 -maxrate 11M -bufsize 22M -profile:v high \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:a aac -b:a 256k -movflags +faststart out/lsgc_gala2027_opener_v001.mp4
```

## 2. 三分钟开场大片方案《潮涌》（提案）

- 方案：`scenario.md`
- 风格样帧：`frames/out/F1–F6.jpg`，总览图 `contact_sheet.jpg`
- 重新渲染：`node tools/render_frames.js`
