# 🎵 酷我音乐盒 — 仿制版

> **PyQt5 桌面端音乐播放器** | 粉白少女风 | pygame.mixer 音频引擎
>
> 📦 已打包为 Windows EXE · 开箱即用

---

## 🖼️ 界面预览

```
┌──────────────────────────────────────────────────────────┐
│  🎵 酷我音乐盒    🔍 搜索歌名、歌手...      [搜索]       │
├───────────┬──────────────────────────┬───────────────────┤
│ 💖 酷我   │  # │ 歌名 │ 歌手 │ 专辑 │ 时长  │  🎤 歌词&封面│
│ 欢迎来到   │ ───┼──────┼──────┼──────┼────── │ ┌──────────┐│
│ 音乐世界   │  1 │ 晴天 │ 周杰伦│ 叶惠美│ 4:29 │ │          ││
│           │  2 │ 光年 │ 邓紫棋│ 光年 │ 3:55 │ │  专辑封面 ││
│《晴天》   │  3 │ 十年 │ 陈奕迅│ 黑白灰│ 3:25 │ │          ││
│ ───────── │ ...│ ...  │ ...  │ ...  │ ...  │ └──────────┘│
│ 🎵 播放   │                          │  晴天 — 周杰伦   │
│ ▶ 晴天    │                          │  歌词行渐变滚动   │
│ 2. 光年   │                          │  当前行粉色高亮   │
│ 3. 十年   │                          │                  │
├───────────┴──────────────────────────┴───────────────────┤
│ 🎵 晴天 - 周杰伦 │ ⏮ ▶ ⏭ │ 01:23 ──●── 04:29 │ 🔊 │ 🔁 │
│ 共 84 首歌曲                                              │
└──────────────────────────────────────────────────────────┘
```

---

## ✨ 核心功能

| 功能 | 说明 |
|---|---|
| **本地音乐扫描** | 启动自动扫描 `music/` 目录，支持 mp3/wav/flac/ogg/m4a/aac |
| **歌名-歌手自动解析** | 文件名 `歌名-歌手名.mp3` 自动拆分为标题和歌手 |
| **音频时长读取** | 优先 mutagen，回退 pygame.mixer.Sound，保证进度条精准 |
| **播放控制** | 播放/暂停、上一首/下一首、进度条拖拽跳转、音量调节 |
| **播放模式** | 顺序播放 / 单曲循环 / 随机播放 |
| **搜索筛选** | 实时按歌名/歌手筛选当前列表 |
| **歌词显示** | LRC 歌词解析 + 当前行粉色高亮 + 前后行渐变效果 + 自动滚动 |
| **专辑封面** | 圆角卡片展示，无封面时显示精美占位 |
| **播放列表** | 左侧实时显示播放队列 + ▶ 标记当前播放 |
| **异常弹窗** | 自定义深色风格弹窗 + 全局异常捕获 |
| **EXE 打包** | 已打包为独立可执行文件，无需安装 Python |

---

## 🚀 快速开始

### 方式一：运行 EXE（推荐）

```
双击  dist/KuwoMusicPlayer/KuwoMusicPlayer.exe
```

> 将 mp3 文件放入 `music/` 文件夹后启动即可。
> 将 lrc 歌词文件放入 `lyrics/` 文件夹可同步显示歌词。
> 将 jpg 封面图放入 `assets/images/` 文件夹可显示专辑封面。

### 方式二：Python 源码运行

```bash
pip install PyQt5 pygame
python main.py
```

---

## 📁 项目结构

```
期末答辩/
│
├── config.py            # 全局配置：配色、字体、路径、枚举
├── player_core.py       # 纯逻辑播放器核心（pygame.mixer + pyqtSignal）
├── main.py              # 主窗口入口 + 信号/槽接线板
│
├── left_nav.py          # 左侧面板：欢迎语 + 播放列表
├── song_list.py         # 中间歌曲列表表格
├── control_bar.py       # 底部播放控制栏
├── lyric_display.py     # 右侧歌词/封面显示
├── search_bar.py        # 顶部搜索框
├── error_dialog.py      # 自定义弹窗 + 全局异常捕获
│
├── music/               # 音频文件目录
├── lyrics/              # LRC 歌词文件目录
├── assets/
│   ├── icons/           # 图标
│   └── images/          # 封面图片
│
├── dist/
│   └── KuwoMusicPlayer/ # ⭐ 打包好的 EXE
│       ├── KuwoMusicPlayer.exe
│       ├── music/
│       ├── lyrics/
│       └── assets/
│
└── README.md
```

---

## 🏗️ 架构设计

### 三层解耦

```
┌──────────────────────────────────────┐
│  UI 层（6 个独立模块）               │
│  left_nav / song_list / control_bar  │
│  lyric_display / search_bar / error  │
│  只发射/接收信号，不碰音频底层        │
├──────────────────────────────────────┤
│  接线层（main.py）                   │
│  唯一的 signal.connect(slot) 发生地  │
│  所有模块在此解耦对接                 │
├──────────────────────────────────────┤
│  逻辑层（player_core.py）            │
│  纯逻辑 MusicPlayer 类               │
│  零 GUI 依赖，可独立单元测试          │
└──────────────────────────────────────┘
```

### 信号流转

```
player_core.MusicPlayer
    │
    ├── position_changed(int) ──► control_bar.update_progress()
    │                           ──► lyric_display.highlight_line()
    │
    ├── playback_started(dict) ──► song_list.highlight_current_song()
    │                            ──► control_bar.update_now_playing()
    │                            ──► lyric_display.load_lyrics()
    │                            ──► left_panel 更新播放列表
    │
    ├── playback_paused(bool)  ──► control_bar.toggle_play_icon()
    │
    └── playback_stopped()     ──► reset all UI components

控制流（UI → 播放器）：
    left_panel.song_requested ──► player.play()
    song_list.song_clicked    ──► player.play()
    control_bar buttons       ──► toggle_pause / seek / volume ...
    search_bar.search_requested ──► song_list.filter_songs()
```

---

## 🎨 配色方案

| 用途 | 色值 | 名称 |
|---|---|---|
| 主色调 | `#FF6B9D` | 暖玫红 |
| 深玫红 | `#E5507D` | 悬停/按下 |
| 背景 | `#FFF0F3` | 浅粉底 |
| 面板 | `#FFFFFF` | 纯白 |
| 分隔线 | `#FFE4EC` | 淡粉 |
| 主文字 | `#5D3A4A` | 深紫褐 |
| 次要文字 | `#B8909E` | 灰粉 |

---

## 🎵 歌曲文件命名规范

```
music/
  歌名-歌手名.mp3          ← 正确
  晴天-周杰伦.mp3           ← 正确
  光年之外-邓紫棋.mp3       ← 正确
  晴天.mp3                 ← ⚠️ 可播放，但歌手显示"未知歌手"
  歌手 - 歌名.mp3          ← ❌ 不推荐（空格会导致解析不准）
```

歌词文件（可选）放在 `lyrics/` 目录，与歌曲同名：

```
lyrics/
  晴天-周杰伦.lrc
  光年之外-邓紫棋.lrc
```

---

## 🔧 播放器 API 速查

### 信号（播放器 → UI）

| 信号 | 参数 | 触发时机 |
|---|---|---|
| `position_changed` | `int`（秒） | 每 100ms |
| `playback_started` | `dict`（SongDict） | 新歌开始播放 |
| `playback_paused` | `bool` | 暂停/恢复 |
| `playback_stopped` | 无 | 停止播放 |
| `mode_changed` | `PLAY_MODE` | 模式切换 |

### 方法（UI 可调用）

| 方法 | 说明 |
|---|---|
| `play(song_dict)` | 播放指定歌曲 |
| `toggle_pause()` | 切换播放/暂停 |
| `stop()` | 停止播放 |
| `set_volume(0-100)` | 设置音量 |
| `seek(seconds)` | 跳转到指定秒数 |
| `set_playlist(songs, start_index=0, auto_play=False)` | 设置播放列表 |
| `cycle_play_mode()` | 循环切换播放模式（顺序→单曲循环→随机） |
| `_play_next()` / `_play_previous()` | 上一首/下一首 |

---

## 📦 EXE 打包说明

```bash
pip install pyinstaller
cd e:/python/music_player
pyinstaller --onedir --windowed --name="KuwoMusicPlayer" \
  --hidden-import=pygame --hidden-import=pygame._sdl2 \
  --hidden-import=mutagen --noconfirm main.py
```

打包后复制 `music/` `lyrics/` `assets/` 到 exe 同级目录即可分发。

> ⚠️ PyInstaller 不支持中文路径（`期末答辩`），构建时需复制到纯 ASCII 目录。

---

## 🐛 已知限制

| 问题 | 说明 | 状态 |
|---|---|---|
| duration=0 的文件 | mutagen 和 pygame 都读不到时长时显示 `--:--` | 滑块仍可用 |
| 在线功能 | 无网络播放能力，仅本地音乐 | 设计如此 |
| macOS/Linux | 未测试，理论上 PyQt5 跨平台 | 待验证 |

---

## 📋 技术栈

| 组件 | 技术 |
|---|---|
| GUI 框架 | PyQt5 |
| 音频引擎 | pygame.mixer |
| 音频元数据 | mutagen（可选） |
| 打包工具 | PyInstaller |
| 语言 | Python 3 |

---

## 👥 团队分工

| 角色 | 成员 | 模块 |
|---|---|---|
| 1号·总架构师 | 张涵博 | config.py / player_core.py / main.py / left_nav.py / 集成 |
| 2号 | 陈沫然 | song_list.py（中间歌曲表格） |
| 3号 | 秦梦晴 | control_bar.py（底部控制栏） |
| 4号 | 刘靖宇 | lyric_display.py（右侧歌词/封面） |
| 5号 | 秦文娟 | search_bar.py + error_dialog.py（搜索+弹窗+美化） |

---

> 📅 最后更新：2026-06-05
> 👤 维护：1号 — 张涵博（总架构师）
> 📦 EXE 版本：v2.0.0
