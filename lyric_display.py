"""
===============================================================================
  右侧歌词/封面显示  lyric_display.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 显示当前歌曲的专辑封面图（圆角卡片风格）。
    2. 解析 .lrc 歌词文件并逐行展示，当前行粉色高亮 + 前後行渐变。
    3. 根据播放进度自动高亮行并滚动到视野中央。

  公开方法（外部 → UI）：
    load_lyrics(dict)      - 加载新歌的歌词和封面
    highlight_line(int)    - 根据秒数高亮歌词行
    clear_lyrics()         - 清空歌词和封面

  作者：4号 — 刘靖宇
===============================================================================
"""

import os
import re
import sys
from typing import Optional, List, Tuple

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QScrollArea,
    QFrame,
    QApplication,
)
from PyQt5.QtCore import Qt, QTimer, QEasingCurve, QPropertyAnimation
from PyQt5.QtGui import QPixmap, QFont, QPalette, QColor

from config import COLORS, FONTS


# ============================================================================
#  LRC 歌词解析器
# ============================================================================
class LrcParser:
    """ .lrc 歌词文件解析器。 """

    TIME_TAG_PATTERN = re.compile(r'\[(\d{2}):(\d{2})\.(\d{2,3})\]')

    @classmethod
    def parse_file(cls, lrc_path: str) -> List[Tuple[float, str]]:
        """解析 .lrc 文件，返回 [(秒数, 歌词文本), ...]。"""
        if not lrc_path or not os.path.isfile(lrc_path):
            return []

        lines = []
        try:
            with open(lrc_path, "r", encoding="utf-8") as f:
                raw_lines = f.readlines()
        except UnicodeDecodeError:
            try:
                with open(lrc_path, "r", encoding="gbk") as f:
                    raw_lines = f.readlines()
            except Exception:
                return []

        for raw in raw_lines:
            raw = raw.strip()
            if not raw:
                continue
            matches = list(cls.TIME_TAG_PATTERN.finditer(raw))
            if not matches:
                continue
            text = cls.TIME_TAG_PATTERN.sub("", raw).strip()
            if not text:
                continue
            for m in matches:
                minutes, seconds = int(m.group(1)), int(m.group(2))
                cs_str = m.group(3)
                cs_val = int(cs_str) if len(cs_str) == 2 else int(cs_str) / 10.0
                total = minutes * 60 + seconds + cs_val / 100.0
                lines.append((round(total, 2), text))

        lines.sort(key=lambda x: x[0])
        return lines

    @classmethod
    def parse_text(cls, text: str) -> List[Tuple[float, str]]:
        """直接解析 LRC 文本内容。"""
        lines = []
        for raw in text.strip().split("\n"):
            raw = raw.strip()
            if not raw:
                continue
            matches = list(cls.TIME_TAG_PATTERN.finditer(raw))
            if not matches:
                continue
            lyric_text = cls.TIME_TAG_PATTERN.sub("", raw).strip()
            if not lyric_text:
                continue
            for m in matches:
                minutes, seconds = int(m.group(1)), int(m.group(2))
                cs = m.group(3)
                cs_val = int(cs) if len(cs) == 2 else int(cs) / 10.0
                total = minutes * 60 + seconds + cs_val / 100.0
                lines.append((round(total, 2), lyric_text))
        lines.sort(key=lambda x: x[0])
        return lines


# ============================================================================
#  歌词/封面显示组件
# ============================================================================
class LyricDisplayWidget(QWidget):
    """
    右侧歌词与专辑封面显示组件。

    布局：
      ┌────────────────────┐
      │    专辑封面卡片      │
      │  ╭──────────────╮  │
      │  │              │  │
      │  │   🎵 封面    │  │
      │  │              │  │
      │  ╰──────────────╯  │
      │   歌名 — 歌手       │
      ├────────────────────┤
      │    歌词行（渐变）    │
      │    ...  较弱  ...   │
      │  ▶ 当前行·粉色高亮  │
      │    ...  较弱  ...   │
      └────────────────────┘
    """

    # 渐变范围常量
    FADE_RANGE = 4   # 当前行前后各 N 行做渐变

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._lyrics: List[Tuple[float, str]] = []
        self._lyric_labels: List[QLabel] = []
        self._current_line: int = -1

        self._init_ui()
        self._apply_style()

    # ========================  UI 搭建  ========================

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 12, 10, 12)
        layout.setSpacing(10)

        # ---- 标题 ----
        self.panel_title = QLabel("🎤 歌词 & 封面", self)
        self.panel_title.setAlignment(Qt.AlignCenter)
        self.panel_title.setFixedHeight(32)
        layout.addWidget(self.panel_title)

        # ---- 封面卡片容器 ----
        cover_card = QFrame(self)
        cover_card.setObjectName("coverCard")
        cover_card.setFixedHeight(260)
        card_layout = QVBoxLayout(cover_card)
        card_layout.setContentsMargins(20, 12, 20, 12)
        card_layout.setSpacing(8)

        # 封面图
        self.cover_label = QLabel(self)
        self.cover_label.setFixedSize(200, 200)
        self.cover_label.setAlignment(Qt.AlignCenter)
        cv_wrapper = QVBoxLayout()
        cv_wrapper.setAlignment(Qt.AlignCenter)
        cv_wrapper.addWidget(self.cover_label)
        card_layout.addLayout(cv_wrapper)

        # 歌曲名
        self.song_info_label = QLabel("", self)
        self.song_info_label.setAlignment(Qt.AlignCenter)
        self.song_info_label.setFixedHeight(24)
        card_layout.addWidget(self.song_info_label)

        layout.addWidget(cover_card)

        # ---- 歌词滚动区域 ----
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.lyric_container = QWidget()
        self.lyric_container.setObjectName("lyricContainer")
        self.lyric_layout = QVBoxLayout(self.lyric_container)
        self.lyric_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.lyric_layout.setContentsMargins(12, 40, 12, 40)
        self.lyric_layout.setSpacing(10)

        self._placeholder_label = QLabel("等待播放...", self.lyric_container)
        self._placeholder_label.setAlignment(Qt.AlignCenter)
        self.lyric_layout.addWidget(self._placeholder_label)

        self.scroll_area.setWidget(self.lyric_container)
        layout.addWidget(self.scroll_area, stretch=1)

    def _apply_style(self) -> None:
        """应用粉白少女风样式。"""
        self.setStyleSheet(f"""
            LyricDisplayWidget {{
                background-color: {COLORS.BG_MEDIUM};
                border-left: 2px solid {COLORS.BG_LIGHT};
            }}
            #coverCard {{
                background-color: {COLORS.BG_DARK};
                border: 2px solid {COLORS.PRIMARY_PINK_LIGHT};
                border-radius: 16px;
            }}
            #lyricContainer {{
                background-color: transparent;
            }}
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {COLORS.PRIMARY_PINK_LIGHT};
                border-radius: 3px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {COLORS.PRIMARY_PINK};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
            }}
        """)

        self.panel_title.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(16, bold=True)}; border: none;"
        )
        self.song_info_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(13, bold=True)}; border: none;"
        )

    # ========================  公开方法  ========================

    def load_lyrics(self, song: dict) -> None:
        """加载新歌的歌词和封面。"""
        title = song.get("title", "未知")
        artist = song.get("artist", "未知")
        self.song_info_label.setText(f"{title} — {artist}")

        cover_path = song.get("cover_path", "")
        self._load_cover(cover_path)

        lrc_path = song.get("lrc_path", "")
        self._lyrics = LrcParser.parse_file(lrc_path)
        self._current_line = -1
        self._rebuild_lyric_labels()

    def highlight_line(self, seconds: int) -> None:
        """根据当前播放秒数，高亮对应的歌词行。"""
        if not self._lyrics or not self._lyric_labels:
            return

        target_line = -1
        for i, (t, _) in enumerate(self._lyrics):
            if t <= seconds:
                target_line = i
            else:
                break

        if target_line == self._current_line:
            return

        # 刷新所有标签的渐变样式
        total = len(self._lyric_labels)
        for i, label in enumerate(self._lyric_labels):
            dist = abs(i - target_line)
            self._apply_lyric_style(label, dist, is_current=(dist == 0))

        # 滚动到当前行
        if target_line >= 0 and target_line < total:
            target_widget = self._lyric_labels[target_line]
            self.scroll_area.ensureWidgetVisible(target_widget, 80, 120)

        self._current_line = target_line

    def clear_lyrics(self) -> None:
        """清空歌词和封面显示。"""
        self._lyrics = []
        self._current_line = -1
        self.song_info_label.setText("")
        self.cover_label.clear()
        self.cover_label.setText("🎵")
        self.cover_label.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; "
            f"{FONTS.get_font(36)}; border: none; "
            f"background-color: transparent;"
        )
        self._rebuild_lyric_labels()

    # ========================  内部方法  ========================

    def _load_cover(self, cover_path: str) -> None:
        """加载专辑封面图，圆角卡片展示。"""
        if cover_path and os.path.isfile(cover_path):
            pixmap = QPixmap(cover_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.cover_label.setPixmap(scaled)
                self.cover_label.setStyleSheet("border: none; border-radius: 12px;")
                return

        # 无封面：精美占位
        self.cover_label.clear()
        self.cover_label.setText("🎵\n暂无封面")
        self.cover_label.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK_LIGHT}; "
            f"{FONTS.get_font(16)}; "
            f"background-color: {COLORS.BG_MEDIUM}; "
            f"border: 3px dashed {COLORS.PRIMARY_PINK_LIGHT}; "
            f"border-radius: 100px;"
        )

    def _apply_lyric_style(self, label: QLabel, distance: int, is_current: bool) -> None:
        """
        根据与当前行的距离，应用渐变样式。

        当前行: 大号粉色粗体
        距离 1-2: 中号灰粉色
        距离 3+: 小号浅灰色
        """
        if is_current:
            label.setStyleSheet(
                f"color: {COLORS.PRIMARY_PINK}; "
                f"{FONTS.get_font(18, bold=True)}; "
                f"border: none;"
            )
        elif distance <= 1:
            opacity = 0.8
            label.setStyleSheet(
                f"color: {COLORS.TEXT_PRIMARY}; "
                f"{FONTS.get_font(15)}; "
                f"border: none; opacity: {opacity};"
            )
        elif distance <= 2:
            label.setStyleSheet(
                f"color: {COLORS.TEXT_PRIMARY}; "
                f"{FONTS.get_font(13)}; "
                f"border: none;"
            )
        elif distance <= 3:
            label.setStyleSheet(
                f"color: {COLORS.TEXT_SECONDARY}; "
                f"{FONTS.get_font(12)}; "
                f"border: none;"
            )
        else:
            label.setStyleSheet(
                f"color: {COLORS.TEXT_SECONDARY}; "
                f"{FONTS.get_font(11)}; "
                f"border: none;"
            )

    def _rebuild_lyric_labels(self) -> None:
        """根据 _lyrics 数据重新构建歌词 QLabel 列表。"""
        for label in self._lyric_labels:
            label.deleteLater()
        self._lyric_labels.clear()

        if self._placeholder_label:
            self._placeholder_label.deleteLater()
            self._placeholder_label = None

        if not self._lyrics:
            self._placeholder_label = QLabel("💿 纯音乐，请欣赏 🎼", self.lyric_container)
            self._placeholder_label.setAlignment(Qt.AlignCenter)
            self._placeholder_label.setStyleSheet(
                f"color: {COLORS.PRIMARY_PINK_LIGHT}; "
                f"{FONTS.get_font(16, bold=True)}; "
                f"border: none;"
            )
            self.lyric_layout.addWidget(self._placeholder_label)
            return

        for _, text in self._lyrics:
            label = QLabel(text, self.lyric_container)
            label.setAlignment(Qt.AlignCenter)
            label.setWordWrap(True)
            # 默认样式（最弱的远距离样式）
            label.setStyleSheet(
                f"color: {COLORS.TEXT_SECONDARY}; "
                f"{FONTS.get_font(11)}; "
                f"border: none;"
            )
            self.lyric_layout.addWidget(label)
            self._lyric_labels.append(label)


# ============================================================================
#  独立运行测试
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = LyricDisplayWidget()
    w.setMinimumWidth(280)
    w.setWindowTitle("5号 — 歌词/封面显示（独立测试）")

    test_lrc = """[00:05.00]这是第一句歌词
[00:10.50]故事的小黄花
[00:15.80]从出生那年就飘着
[00:21.20]童年的荡秋千
[00:26.50]随记忆一直晃到现在
[00:32.00]Re So So Si Do Si La
[00:37.50]So La Si Si Si Si La Si La So
[00:43.00]吹着前奏望着天空
[00:48.50]我想起花瓣试着掉落
[00:55.00]为你翘课的那一天
[01:00.50]花落的那一天
[01:05.80]教室的那一间
[01:11.20]我怎么看不见
[01:16.50]消失的下雨天
[01:22.00]我好想再淋一遍"""

    import tempfile
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".lrc", delete=False, encoding="utf-8")
    tmp.write(test_lrc)
    tmp.close()

    test_song = {"title": "晴天", "artist": "周杰伦", "lrc_path": tmp.name, "cover_path": ""}
    w.load_lyrics(test_song)

    seconds = [0]
    def simulate():
        seconds[0] += 1
        w.highlight_line(seconds[0])
        if seconds[0] > 90:
            timer.stop()
            os.unlink(tmp.name)

    timer = QTimer()
    timer.timeout.connect(simulate)
    timer.start(500)

    w.show()
    sys.exit(app.exec_())
