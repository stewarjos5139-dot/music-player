"""
===============================================================================
  主程序入口  main.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 构建主窗口 MainWindow（QMainWindow），划分界面布局骨架。
    2. 实例化底层播放器 MusicPlayer，作为整个应用的"心脏"。
    3. 编写信号→槽的前瞻性对接代码，为 2~6 号组员的 UI 模块预留接入点。
    4. 在组员代码交付前，用占位 QLabel 填充各区域，保证程序可独立运行预览。

  架构总览（给全体组员）：
    ┌──────────────────────────────────────────────────────────────────────┐
    │  MainWindow (QMainWindow)                    标题栏 + 菜单            │
    │  ┌────────────────────────────────────────────────────────────────┐  │
    │  │  [2号] 左侧歌单面板  │  [3号] 中间歌曲列表  │  [5号] 右侧歌词    │  │
    │  │  QListWidget 或     │  QTableWidget 或    │  歌词滚动 + 封面   │  │
    │  │  自定义 TreeWidget  │  自定义 QListWidget │  QScrollArea       │  │
    │  │  (宽 ≈ 220px)      │  (弹性宽度)         │  (宽 ≈ 280px)     │  │
    │  └────────────────────────────────────────────────────────────────┘  │
    │  ┌────────────────────────────────────────────────────────────────┐  │
    │  │  [4号] 底部播放控制栏                                           │  │
    │  │  播放/暂停、上一首/下一首、进度条、音量滑块、播放模式按钮         │  │
    │  │  (高 ≈ 70px, 宽 = 100%)                                        │  │
    │  └────────────────────────────────────────────────────────────────┘  │
    └──────────────────────────────────────────────────────────────────────┘

  信号流转图（关键！请仔细阅读）：
    player_core.MusicPlayer
         │
         ├── position_changed(int) ──┬──► [4号] 控制栏.update_progress(sec)
         │                           └──► [5号] 歌词组件.highlight_line(sec)
         │
         ├── playback_started(dict) ───► [3号] 列表.highlight_current_song(dict)
         │                              [4号] 控制栏.update_now_playing(dict)
         │                              [5号] 歌词组件.load_lyrics(dict)
         │
         ├── playback_paused(bool) ───► [4号] 控制栏.toggle_play_icon(paused)
         │
         ├── playback_stopped() ──────► [4号] 控制栏.reset_ui()

  上游信号（从 UI 组件流向播放器）：
    [2号] song_requested(dict)       ──►  player.play(dict)
    [3号] song_clicked(dict)       ──►  player.play(dict)
    [4号] btn_play_pause_clicked()  ──►  player.toggle_pause()
    [4号] btn_next_clicked()        ──►  player._play_next()
    [4号] btn_prev_clicked()        ──►  player._play_previous()
    [4号] volume_changed(v)         ──►  player.set_volume(v)
    [4号] progress_seek(sec)        ──►  player.seek(sec)
    [4号] mode_btn_clicked()        ──►  player.cycle_play_mode()
    [6号] search_requested(str)     ──►  [3号] 列表.filter_songs(keyword)

  作者：1号 — 张涵博（总架构师）
===============================================================================
"""

import sys

from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QSplitter,
    QLabel,
    QStatusBar,
    QDesktopWidget,
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QPalette, QColor

# 导入 1 号编写的核心模块
from config import (
    COLORS,
    FONTS,
    WINDOW_SIZE,
    PLAY_MODE,
    PROJECT_ROOT,
    MUSIC_DIR,
    LYRICS_DIR,
    IMAGES_DIR,
    SUPPORTED_AUDIO_EXTENSIONS,
)
from player_core import MusicPlayer

# ================================================================
#  导入各组员模块（全部已交付）
# ================================================================
from left_nav import LeftNavigationPanel           # 1号 — 张涵博
from song_list import SongListWidget               # 2号 — 陈沫然
from control_bar import ControlBarWidget           # 3号 — 秦梦晴
from lyric_display import LyricDisplayWidget       # 4号 — 刘靖宇
from search_bar import SearchBarWidget             # 5号 — 秦文娟
from error_dialog import (
    show_error_dialog,
    show_info_dialog,
    show_confirm_dialog,
    install_global_exception_hook,
)                                                  # 5号 — 秦文娟


# ============================================================================
#  主窗口  MainWindow
# ============================================================================
class MainWindow(QMainWindow):
    """
    酷我音乐盒主窗口。

    这是整个项目的"骨架"——所有组员的 UI 模块最终都嵌入到这个窗口中。
    窗口使用 QSplitter + QVBoxLayout 实现弹性布局，支持用户拖拽调整各区域大小。
    """

    def __init__(self):
        super().__init__()

        # ======================== 窗口基本属性 ========================
        self.setWindowTitle("🎵 樱韵音乐盒 ")
        self.resize(WINDOW_SIZE.WIDTH, WINDOW_SIZE.HEIGHT)
        self.setMinimumSize(WINDOW_SIZE.MIN_WIDTH, WINDOW_SIZE.MIN_HEIGHT)

        # 窗口居中显示
        self._center_on_screen()

        # ======================== 全局深色主题 ========================
        self._apply_dark_theme()

        # ======================== 实例化核心播放器 ========================
        # MusicPlayer 是整个应用的"心脏"——所有音频操作都通过它完成。
        # 传入 self 作为 parent，确保 Qt 自动管理其生命周期。
        self.player = MusicPlayer(parent=self)

        # ======================== 构建 UI 骨架 ========================
        self._build_central_layout()
        self._build_status_bar()

        # ======================== 连接信号与槽 ========================
        self._connect_player_signals()
        self._connect_ui_signals()

        # ======================== 启动后操作 ========================
        QTimer.singleShot(100, self._post_init_actions)

    # ====================================================================
    #  窗口辅助
    # ====================================================================

    def _center_on_screen(self) -> None:
        """将窗口移动到屏幕中央。"""
        screen_geo = QDesktopWidget().availableGeometry()
        center = screen_geo.center()
        frame_geo = self.frameGeometry()
        frame_geo.moveCenter(center)
        self.move(frame_geo.topLeft())

    def _apply_dark_theme(self) -> None:
        """为整个 QApplication 应用粉白主题调色板。"""
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
        palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
        palette.setColor(QPalette.Base, QColor(COLORS.BG_MEDIUM))
        palette.setColor(QPalette.AlternateBase, QColor(COLORS.BG_LIGHT))
        palette.setColor(QPalette.ToolTipBase, QColor(COLORS.BG_MEDIUM))
        palette.setColor(QPalette.ToolTipText, QColor(COLORS.TEXT_PRIMARY))
        palette.setColor(QPalette.Text, QColor(COLORS.TEXT_PRIMARY))
        palette.setColor(QPalette.Button, QColor(COLORS.BG_MEDIUM))
        palette.setColor(QPalette.ButtonText, QColor(COLORS.TEXT_PRIMARY))
        palette.setColor(QPalette.BrightText, QColor(COLORS.TEXT_HIGHLIGHT))
        palette.setColor(QPalette.Highlight, QColor(COLORS.PRIMARY_PINK))
        palette.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
        self.setPalette(palette)

    # ====================================================================
    #  构建中央布局骨架
    # ====================================================================

    def _build_central_layout(self) -> None:
        """
        构建主窗口的中央区域布局，使用各组员交付的真实组件。

        布局结构：
        ┌──────────────────────────────────────────────────────────┐
        │  [5号] 搜索框                                            │
        ├────────────────────┬──────────────────┬──────────────────┤
        │  [1号] 左侧歌单     │  [2号] 中间列表   │  [4号] 右侧歌词   │
        ├────────────────────┴──────────────────┴──────────────────┤
        │  [3号] 底部控制栏                                         │
        └──────────────────────────────────────────────────────────┘
        """
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(6, 6, 6, 6)
        root_layout.setSpacing(4)

        # ================================================================
        #  顶部搜索栏（5号 — 秦文娟）
        # ================================================================
        self.top_bar = SearchBarWidget(self)
        self.top_bar.setFixedHeight(50)
        root_layout.addWidget(self.top_bar)

        # ================================================================
        #  中间三栏区域
        # ================================================================
        self.content_splitter = QSplitter(Qt.Horizontal)
        self.content_splitter.setHandleWidth(2)
        self.content_splitter.setStyleSheet(
            f"QSplitter::handle {{ background-color: {COLORS.PRIMARY_PINK}; width: 2px; }}"
        )

        # -------- 左侧面板：歌单导航（1号 — 张涵博）--------
        self.left_panel = LeftNavigationPanel(self)
        self.left_panel.setMinimumWidth(200)
        self.left_panel.setMaximumWidth(380)
        self.content_splitter.addWidget(self.left_panel)

        # -------- 中间面板：歌曲列表（2号 — 陈沫然）--------
        self.center_panel = SongListWidget(self)
        self.center_panel.setMinimumWidth(300)
        self.content_splitter.addWidget(self.center_panel)

        # -------- 右侧面板：歌词/封面（4号 — 刘靖宇）--------
        self.right_panel = LyricDisplayWidget(self)
        self.right_panel.setMinimumWidth(220)
        self.right_panel.setMaximumWidth(420)
        self.content_splitter.addWidget(self.right_panel)

        self.content_splitter.setSizes([260, 580, 320])
        root_layout.addWidget(self.content_splitter, stretch=1)

        # ================================================================
        #  底部播放控制栏（3号 — 秦梦晴）
        # ================================================================
        self.bottom_bar = ControlBarWidget(self)
        self.bottom_bar.setFixedHeight(115)
        root_layout.addWidget(self.bottom_bar)

    # ====================================================================
    #  状态栏
    # ====================================================================

    def _build_status_bar(self) -> None:
        """构建底部状态栏，显示当前播放信息。"""
        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet(
            f"background-color: {COLORS.BG_DARK}; "
            f"color: {COLORS.TEXT_SECONDARY}; "
            f"{FONTS.get_font(13)}"
        )
        self.status_label = QLabel("就绪 — 等待播放")
        self.status_bar.addWidget(self.status_label)
        self.setStatusBar(self.status_bar)

    # ====================================================================
    #  核心：信号与槽的前瞻性对接
    #  ====================================================================
    #  以下是整个项目"解耦"的关键代码。
    #
    #  设计原则：
    #    1. 播放器（player_core）只发射信号，不知道谁在监听。
    #    2. UI 组件（2~6号）只调用 player 的公开方法，不直接操作其内部状态。
    #    3. main.py 是唯一的"接线板"——所有信号连接都在这里完成。
    #
    #  这意味着：
    #    - 任何组员的模块可以独立开发、独立测试。
    #    - 替换某个 UI 组件时，只需修改 main.py 中的连接代码，不影响其他模块。
    #    - player_core 可以被任何 PyQt 项目复用。

    def _connect_player_signals(self) -> None:
        """
        【核心方法】将播放器信号连接到 UI 组件槽函数。

        这是整个项目的"神经系统"——所有实时交互都依赖这些连接。
        组员请仔细阅读下面的注释，理解你的模块需要接收/发送哪些信号。
        """

        # ---- 信号 1: position_changed(int) ----
        # 每 100ms 发射一次当前播放秒数。
        # 同时驱动 [4号] 控制栏的进度条 和 [5号] 歌词组件的高亮。
        self.player.position_changed.connect(self._on_position_changed)

        # ---- 信号 2: playback_started(dict) ----
        # 新歌开始播放时发射。
        # 需要通知 [3号] 高亮当前行、[4号] 更新歌曲信息、[5号] 加载歌词。
        self.player.playback_started.connect(self._on_playback_started)

        # ---- 信号 3: playback_paused(bool) ----
        # 暂停/恢复时发射。
        # [4号] 控制栏需要据此切换播放/暂停图标。
        self.player.playback_paused.connect(self._on_playback_paused)

        # ---- 信号 4: playback_stopped() ----
        # 停止播放时发射。
        # [4号] 控制栏需要重置进度条和歌曲信息。
        self.player.playback_stopped.connect(self._on_playback_stopped)

        # ---- 信号 5: mode_changed(PLAY_MODE) ----
        # 播放模式切换时发射。
        # [4号] 控制栏需要更新模式按钮的图标/文字。
        self.player.mode_changed.connect(self._on_mode_changed)

    def _connect_ui_signals(self) -> None:
        """
        【核心方法】将所有 UI 组件的信号连接到对应槽函数。
        """
        # ================================================================
        # 2号 → 播放器：左侧播放列表点击 → 播放
        # ================================================================
        self.left_panel.song_requested.connect(self._on_song_clicked)

        # ================================================================
        # 3号 → 播放器：中间歌曲表格点击 → 播放
        # ================================================================
        self.center_panel.song_clicked.connect(self._on_song_clicked)

        # ================================================================
        # 4号 → 播放器：控制按钮 → 播放器方法
        # ================================================================
        self.bottom_bar.btn_play_pause_clicked.connect(self.player.toggle_pause)
        self.bottom_bar.btn_next_clicked.connect(self.player._play_next)
        self.bottom_bar.btn_prev_clicked.connect(self.player._play_previous)
        self.bottom_bar.volume_changed.connect(self.player.set_volume)
        self.bottom_bar.progress_seek.connect(self.player.seek)
        self.bottom_bar.mode_btn_clicked.connect(self.player.cycle_play_mode)

        # ================================================================
        # 6号 → 3号：搜索框 → 歌曲列表筛选
        # ================================================================
        self.top_bar.search_requested.connect(self._on_search_requested)

    # ====================================================================
    #  本地音乐扫描（启动时自动加载到中间列表）
    # ====================================================================

    def _scan_and_load_local_music(self) -> list:
        """
        扫描音乐目录并将歌曲列表加载到中间面板。

        Returns:
            list[SongDict]: 扫描到的歌曲列表
        """
        import os
        songs = []
        if not os.path.isdir(MUSIC_DIR):
            return songs

        song_id = 0
        for filename in sorted(os.listdir(MUSIC_DIR)):
            ext = os.path.splitext(filename)[1].lower()
            if ext not in SUPPORTED_AUDIO_EXTENSIONS:
                continue

            song_id += 1
            name = os.path.splitext(filename)[0]
            file_path = os.path.join(MUSIC_DIR, filename)

            # 解析"歌名-歌手名"格式
            title = name
            artist = "未知歌手"
            if "-" in name:
                parts = name.split("-", 1)
                title = parts[0].strip()
                artist = parts[1].strip() if len(parts) > 1 else "未知歌手"

            # 读取音频时长（优先mutagen，回退pygame）
            duration = 0
            try:
                from mutagen import File as MutagenFile
                audio = MutagenFile(file_path)
                if audio is not None and hasattr(audio.info, 'length'):
                    duration = int(audio.info.length)
            except Exception:
                pass
            # Fallback: 如果 mutagen 失败或未安装，用 pygame 读取
            if duration <= 0:
                try:
                    import pygame.mixer as _mixer
                    if _mixer.get_init() is None:
                        _mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
                    snd = _mixer.Sound(file_path)
                    raw_len = snd.get_length()
                    if raw_len > 0:
                        duration = int(raw_len)
                except Exception:
                    pass

            song = {
                "id": song_id,
                "title": title,
                "artist": artist,
                "album": "未知专辑",
                "duration": duration,
                "file_path": file_path,
                "lrc_path": os.path.join(LYRICS_DIR, f"{name}.lrc"),
                "cover_path": os.path.join(IMAGES_DIR, f"{name}.jpg"),
            }
            if not os.path.isfile(song["lrc_path"]):
                song["lrc_path"] = ""
            if not os.path.isfile(song["cover_path"]):
                song["cover_path"] = ""

            songs.append(song)

        return songs

    # ====================================================================
    #  槽函数实现 —— 响应播放器信号，驱动 UI 更新
    # ====================================================================

    def _on_position_changed(self, seconds: int) -> None:
        """
        播放进度变化时的槽函数。
        同时驱动 [4号] 控制栏进度条 和 [5号] 歌词高亮。
        """
        # 更新状态栏
        duration = self.player.get_duration()
        current_str = self._format_time(seconds)
        total_str = self._format_time(duration)
        song_title = ""
        if self.player.current_song:
            song_title = self.player.current_song.get("title", "")
        self.status_label.setText(
            f"🎵 {song_title}  |  {current_str} / {total_str}"
        )

        # 驱动 4 号控制栏进度条
        self.bottom_bar.update_progress(seconds)

        # 驱动 5 号歌词高亮
        self.right_panel.highlight_line(seconds)

    def _on_playback_started(self, song: dict) -> None:
        """
        新歌开始播放时的槽函数。
        通知 [3号] [4号] [5号] 更新各自显示。
        """
        title = song.get("title", "未知")
        artist = song.get("artist", "未知")
        self.status_label.setText(f"正在播放: {title} — {artist}")

        # 3 号列表：高亮当前播放行
        self.center_panel.highlight_current_song(song)

        # 4 号控制栏：更新歌曲信息 + 进度条范围
        self.bottom_bar.update_now_playing(song)

        # 5 号歌词：加载新歌词和封面
        self.right_panel.load_lyrics(song)

        # 更新左侧播放列表 + 正在播放信息
        self.left_panel.update_playlist(self.player.playlist, self.player.current_index)
        self.left_panel.set_now_playing(song)

        # 6 号搜索栏：显示当前歌曲数
        self.top_bar.set_info_text(f"共 {len(self.player.playlist)} 首")

    def _on_playback_paused(self, paused: bool) -> None:
        """暂停/恢复时通知 [4号] 控制栏切换图标。"""
        state = "⏸ 已暂停" if paused else "▶ 播放中"
        self.status_label.setText(state)
        self.bottom_bar.toggle_play_icon(paused)

    def _on_playback_stopped(self) -> None:
        """停止播放时通知各模块重置 UI。"""
        self.status_label.setText("⏹ 已停止")
        self.bottom_bar.reset_ui()
        self.center_panel.clear_highlight()
        self.right_panel.clear_lyrics()
        self.left_panel.update_playlist(self.player.playlist, current_index=-1)

    def _on_mode_changed(self, mode: PLAY_MODE) -> None:
        """播放模式切换时通知各组件更新图标/文字。"""
        mode_names = {
            PLAY_MODE.SEQUENTIAL: "顺序播放",
            PLAY_MODE.SINGLE_LOOP: "单曲循环",
            PLAY_MODE.RANDOM: "随机播放",
        }
        name = mode_names.get(mode, "未知")
        self.status_label.setText(f"模式: {name}")
        self.bottom_bar.update_mode_display(mode)
        self.left_panel.set_mode_text(name)

    # ====================================================================
    #  信号转发槽函数（UI → UI / UI → 播放器）
    # ====================================================================

    def _on_song_clicked(self, song_dict: dict) -> None:
        """
        [3号] 点击歌曲 / [2号] 点击播放列表 → 播放器播放。
        """
        try:
            self.player.play(song_dict)
            # 更新左侧播放列表当前播放标记
            self.left_panel.update_playlist(self.player.playlist, self.player.current_index)
        except FileNotFoundError as e:
            show_error_dialog(self, "文件错误", str(e))
        except ValueError as e:
            show_error_dialog(self, "格式错误", str(e))
        except RuntimeError as e:
            show_error_dialog(self, "播放错误", str(e))

    def _on_search_requested(self, keyword: str) -> None:
        """
        [6号] 搜索框 → [3号] 列表筛选。
        """
        self.center_panel.filter_songs(keyword)

    # ====================================================================
    #  工具方法
    # ====================================================================

    @staticmethod
    def _format_time(seconds: int) -> str:
        """将秒数格式化为 mm:ss 字符串。"""
        if seconds < 0:
            seconds = 0
        m, s = divmod(seconds, 60)
        return f"{m:02d}:{s:02d}"

    def _post_init_actions(self) -> None:
        """主窗口初始化完成后：扫描本地音乐并加载到中间列表。"""
        try:
            # 启动时自动扫描本地音乐，加载到中间歌曲列表
            local_songs = self._scan_and_load_local_music()
            if local_songs:
                self.center_panel.load_songs(local_songs)
                self.player.set_playlist(local_songs, start_index=0)
                self.left_panel.update_playlist(local_songs, current_index=-1)
                self.top_bar.set_info_text(f"共 {len(local_songs)} 首")
            else:
                self.top_bar.set_info_text("暂无本地音乐")
        except Exception:
            pass  # windowed 模式下 print 可能触发编码错误，静默忽略

    # ====================================================================
    #  窗口关闭事件
    # ====================================================================

    def closeEvent(self, event) -> None:
        """
        窗口关闭时的清理逻辑。
        确保播放器资源被正确释放，避免后台进程残留。
        """
        self.player.shutdown()
        event.accept()


# ============================================================================
#  程序入口
# ============================================================================
def main() -> None:
    """
    应用程序入口函数。
    """
    # PyInstaller windowed 模式无控制台，静默 stdout/stderr 避免 emoji 编码崩溃
    if getattr(sys, 'frozen', False):
        import os as _os
        _devnull = open(_os.devnull, 'w')
        sys.stdout = _devnull
        sys.stderr = _devnull

    app = QApplication(sys.argv)
    app.setApplicationName("樱韵音乐盒")
    app.setApplicationVersion("2.0.0")

    # 安装全局异常捕获钩子（6号 — 秦文娟）
    install_global_exception_hook(app)

    # 设置全局字体
    font = QFont(FONTS.DEFAULT_FAMILY, 12)
    app.setFont(font)

    # 创建并展示主窗口
    window = MainWindow()
    window.show()

    # 进入事件循环
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
