# 丽尚国潮 · Logo 焕新动效

A 20-second logo-refresh film (1920×1080, 30 fps, 120 BPM) rendered from code, with an original score synthesised to the same beat grid.

| Path | What it is |
|---|---|
| `out/lsgc_logo_refresh_v003.mp4` | Final film: motion blur, H.264 + AAC, −14 LUFS |
| `out/lsgc_logo_refresh_v003_share.mp4` | The same film at 8 Mbps (≈19 MB) for chat apps |
| `out/lsgc_logo_refresh_v002_draft.mp4` | Interim draft, no motion blur |
| `scenario.md` | Script and beat-grid shot table (in Chinese) |
| `film/index.html` | The film as a page: `window.__seek(t)` draws any moment; open `index.html?t=10.5` to see one frame |
| `film/events.js` | The shared timeline: every picture cue and every sound cue reads its time from here |
| `film/film.js` | The scenes: old seal → construction → new emblem → wordmark swap → flame → slogan → 1992→2026 → end card |
| `film/logo_paths.js` | Vector paths of the new emblem, the wordmark (per character + red flame), the calligraphy slogan and the old logo |
| `assets/logo_paths.json` | The same vectors as JSON |
| `tools/vectorize.py` | Rebuilds the vectors from the brand PDF's embedded images (potrace) |
| `tools/score.py` | Synthesises the score from `events.js` (guzheng-style plucks, taiko, gong, 808 kit, risers) |
| `audio/score_master.wav` | Mastered score |

**Sources.** The new emblem, the wordmark and the slogan come from the images embedded in `../（已压缩）丽尚国潮集团简介2026.pdf`. The ink landscape and the red pattern band are from the same deck. The old logo is the image supplied in chat. The copy («SINCE 1992», «品牌焕新 2026») comes from the deck.

**Re-render.**
```bash
python3 tools/score.py film/events.js audio/score_raw.wav     # then loudness-normalise to -14 LUFS (ffmpeg loudnorm)
node <higgsfield-motion>/scripts/capture.mjs film/index.html frames --mb 8 --shutter 0.5 --workers 4 --clean
ffmpeg -framerate 30 -i frames/f_%05d.png -i audio/score_master.wav -vf "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -b:v 20M -c:a aac -b:a 256k -shortest out/film.mp4
```
To retime a beat, change its time in `film/events.js`, then re-render both the score and the frames.
