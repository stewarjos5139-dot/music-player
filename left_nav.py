"""
===============================================================================
  左侧欢迎语 & 播放列表面板  left_nav.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 顶部显示欢迎语 + 装饰信息。
    2. 显示当前播放列表（正在播放的歌曲 + 队列中的歌曲）。
    3. 点击播放列表中的歌曲时发射 song_requested(dict) 信号。

  信号约定：
    song_requested = pyqtSignal(dict)
      参数：被点击歌曲的 SongDict。

  公开方法：
    update_playlist(songs, current_index)  → 刷新播放列表显示
    set_now_playing(song_dict)             → 更新"正在播放"区域

  作者：1号 — 张涵博
===============================================================================
"""

import sys
from typing import Optional

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QFrame,
    QApplication,
)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QFont, QColor

from config import COLORS, FONTS


class LeftNavigationPanel(QWidget):
    """
    左侧面板：欢迎语 + 播放列表。

    布局：
      ┌────────────────────┐
      │   💖 欢迎语         │  ← 欢迎文字 + 装饰
      │   下午好，xxx       │
      │  ─────────────────  │
      │   🎵 播放列表       │  ← 标题
      │   1. ▶ 当前歌曲     │  ← 高亮正在播放
      │   2.   下一首        │
      │   3.   再下一首      │
      │   ...               │
      └────────────────────┘
    """

    # ⚠️ 核心信号：用户点击播放列表中的歌曲时发射
    song_requested = pyqtSignal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._current_song_id: Optional[int] = None
        self._mode_text: str = "顺序播放"

        self._init_ui()
        self._apply_style()

    # ======================== UI 搭建 ========================

    def _init_ui(self) -> None:
        """构建左侧面板界面。"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 12, 10, 12)
        layout.setSpacing(8)

        # ======== 欢迎语区域 ========
        welcome_frame = QFrame(self)
        welcome_frame.setFrameShape(QFrame.NoFrame)

        wf_layout = QVBoxLayout(welcome_frame)
        wf_layout.setContentsMargins(8, 12, 8, 12)
        wf_layout.setSpacing(6)

        # 大标题
        self.welcome_title = QLabel("💖 樱韵乐盒", welcome_frame)
        self.welcome_title.setAlignment(Qt.AlignCenter)

        # 欢迎语
        self.welcome_label = QLabel("欢迎来到音乐世界 🎀", welcome_frame)
        self.welcome_label.setAlignment(Qt.AlignCenter)
        self.welcome_label.setWordWrap(True)

        # 副标题
        self.welcome_sub = QLabel("享受每一刻的美好旋律 ✨", welcome_frame)
        self.welcome_sub.setAlignment(Qt.AlignCenter)

        wf_layout.addWidget(self.welcome_title)
        wf_layout.addWidget(self.welcome_label)
        wf_layout.addWidget(self.welcome_sub)

        layout.addWidget(welcome_frame)

        # ======== 分隔线 ========
        sep = QFrame(self)
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(2)
        layout.addWidget(sep)

        # ======== 播放列表区域 ========
        playlist_header = QLabel("🎵 播放列表", self)
        playlist_header.setFixedHeight(30)
        layout.addWidget(playlist_header)

        # 歌曲队列列表
        self.playlist_widget = QListWidget(self)
        self.playlist_widget.itemClicked.connect(self._on_playlist_item_clicked)
        layout.addWidget(self.playlist_widget, stretch=1)

        # ======== 底部统计 ========
        self.stats_label = QLabel("", self)
        self.stats_label.setAlignment(Qt.AlignCenter)
        self.stats_label.setFixedHeight(28)
        layout.addWidget(self.stats_label)

    def _item_size(self):
        from PyQt5.QtCore import QSize
        return QSize(0, 40)

    def _apply_style(self) -> None:
        """应用粉白风格样式。"""
        self.setStyleSheet(f"""
            LeftNavigationPanel {{
                background-color: {COLORS.BG_MEDIUM};
                border-right: 2px solid {COLORS.BG_LIGHT};
            }}
            QFrame {{
                background-color: transparent;
            }}
            QLabel {{
                color: {COLORS.TEXT_PRIMARY};
            }}
            QListWidget {{
                background-color: transparent;
                color: {COLORS.TEXT_PRIMARY};
                border: none;
                outline: none;
                {FONTS.get_font(13)}
            }}
            QListWidget::item {{
                padding: 4px 8px;
                border-radius: 4px;
                border-bottom: 1px solid {COLORS.BG_LIGHT};
            }}
            QListWidget::item:hover {{
                background-color: {COLORS.BG_LIGHT};
            }}
            QListWidget::item:selected {{
                background-color: {COLORS.PRIMARY_PINK_LIGHT};
                color: {COLORS.TEXT_PRIMARY};
            }}
        """)

        # 欢迎语区域样式
        self.welcome_title.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(22, bold=True)}; border: none;"
        )
        self.welcome_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(14)}; border: none;"
        )
        self.welcome_sub.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; {FONTS.get_font(12)}; border: none;"
        )

    # ======================== 事件处理 ========================

    def _on_playlist_item_clicked(self, item: QListWidgetItem) -> None:
        """点击播放列表中的歌曲时发射信号。"""
        song = item.data(Qt.UserRole)
        if song and isinstance(song, dict):
            self.song_requested.emit(song)

    # ======================== 公开方法 ========================

    def update_playlist(self, songs: list, current_index: int = -1) -> None:
        """
        刷新播放列表显示。

        Args:
            songs: SongDict 列表（当前播放队列）
            current_index: 当前正在播放的歌曲索引（-1 表示无）
        """
        self.playlist_widget.clear()
        self._current_song_id = None

        if not songs:
            empty_item = QListWidgetItem("（播放列表为空）")
            empty_item.setFlags(Qt.NoItemFlags)
            self.playlist_widget.addItem(empty_item)
            self.stats_label.setText("")
            return

        for i, song in enumerate(songs):
            title = song.get("title", "未知")
            artist = song.get("artist", "未知")
            dur = song.get("duration", 0)
            if dur > 0:
                m, s = divmod(dur, 60)
                dur_str = f" [{m}:{s:02d}]"
            else:
                dur_str = ""

            # 当前播放的歌曲加 ▶ 标记
            prefix = "▶  " if i == current_index else f"{i + 1}. "
            text = f"{prefix}{title} — {artist}{dur_str}"

            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, song)
            item.setSizeHint(self._item_size())

            if i == current_index:
                self._current_song_id = song.get("id")
                # 粉色背景标记正在播放
                item.setBackground(QColor(COLORS.PRIMARY_PINK_LIGHT))

            self.playlist_widget.addItem(item)
        self.stats_label.setText(f"共 {len(songs)} 首  |  模式: {self._mode_text}")

    def set_mode_text(self, text: str) -> None:
        """由 main.py 在播放模式变化时调用，更新统计区的模式显示。"""
        self._mode_text = text
        # 尝试从已有的播放列表刷新显示
        if hasattr(self, 'playlist_widget') and self.playlist_widget.count() > 0:
            self.stats_label.setText(
                f"共 {self.playlist_widget.count()} 首  |  模式: {self._mode_text}"
            )

    def set_now_playing(self, song: dict) -> None:
        """
        更新欢迎语区域为当前播放信息。

        Args:
            song: 当前播放的 SongDict
        """
        title = song.get("title", "未知")
        artist = song.get("artist", "未知")
        self.welcome_label.setText(f"🎧 正在聆听")
        self.welcome_sub.setText(f"《{title}》— {artist}")


# ============================================================================
#  独立运行测试
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    from PyQt5.QtGui import QPalette, QColor
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    palette.setColor(QPalette.Base, QColor(COLORS.BG_MEDIUM))
    palette.setColor(QPalette.Text, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = LeftNavigationPanel()
    w.setMinimumWidth(220)

    # 测试数据
    test_songs = [
        {"id": 1, "title": "晴天", "artist": "周杰伦", "duration": 269,
         "file_path": "", "lrc_path": "", "cover_path": ""},
        {"id": 2, "title": "光年之外", "artist": "邓紫棋", "duration": 235,
         "file_path": "", "lrc_path": "", "cover_path": ""},
        {"id": 3, "title": "十年", "artist": "陈奕迅", "duration": 205,
         "file_path": "", "lrc_path": "", "cover_path": ""},
        {"id": 4, "title": "稻香", "artist": "周杰伦", "duration": 223,
         "file_path": "", "lrc_path": "", "cover_path": ""},
    ]
    w.update_playlist(test_songs, current_index=0)
    w.set_now_playing(test_songs[0])

    def on_song_requested(song):
        print(f"[测试] 请求播放: {song.get('title')} — {song.get('artist')}")

    w.song_requested.connect(on_song_requested)
    w.setWindowTitle("2号 — 欢迎语&播放列表面板（独立测试）")
    w.show()
    sys.exit(app.exec_())
