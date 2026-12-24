# 小羊百货 · 2027 春节片（定调阶段）

70 年代老百货大楼 + 毛毡布偶定格动画的风格测试。画面全部由代码生成；小丽使用官方原图，不重新建模。
渲染核心和官方素材与 `../newyear2027` 共用，先在那边运行 `npm install`。

```bash
node tools/shot.cjs wide out/wide.png 40 1        # 画面名：wide / close / nian；参数：采样数、缩放
python3 tools/film.py out/wide.png out/wide.jpg   # 胶片调色
```

- `src/kit.js` 材质：毛毡、布纹、绒毛、羊毛卷、长毛、线迹、玻璃眼珠
- `src/puppets.js` 角色：小羊、年兽
- `src/shop.js` 布景与道具
- `src/frames.js` 三张定调图的构图、灯光、镜头
