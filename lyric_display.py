"""
===============================================================================
  右侧歌词/封面显示  lyric_display.py  —  樱韵乐盒音乐播放器
  ===============================================================================
  职责：
    1. 显示当前歌曲的专辑封面图（圆角卡片风格）。
    2. 解析 .lrc 歌词文件并逐行展示，当前行粉色高亮 + 前后行渐变字效。
    3. 根据播放进度实时高亮对应的歌词行，并自动滚动到视野中央。

  包含类：
    LrcParser            —— .lrc 歌词文件解析器（正则提取时间标签）
    LyricDisplayWidget   —— 右侧歌词 & 封面展示组件

  公开方法（外部 → UI，由 main.py 调用）：
    load_lyrics(dict)    —— 加载新歌的歌词和封面
    highlight_line(int)  —— 根据秒数高亮歌词行
    clear_lyrics()       —— 清空歌词和封面

  作者：5号 — 刘靖宇
===============================================================================
"""

# ---------- 标准库 ----------
import os                        # 文件存在性检查、路径操作
import re                        # 正则表达式（解析 LRC 时间标签）
import sys                       # sys.exit() for standalone test
from typing import Optional, List, Tuple  # 类型提示

# ---------- PyQt5 GUI 控件 ----------
from PyQt5.QtWidgets import (
    QWidget,           # 基础窗口
    QVBoxLayout,       # 垂直布局
    QLabel,            # 文本标签（封面、歌词行）
    QScrollArea,       # 滚动区域（歌词滚动容器）
    QFrame,            # 框形容器（封面卡片）
    QApplication,      # Qt 应用实例
)
from PyQt5.QtCore import Qt, QTimer, QEasingCurve, QPropertyAnimation
# Qt: 对齐常量 ｜ QTimer: 模拟播放测试 ｜ QEasingCurve/QPropertyAnimation: 动画（保留以备后续扩展）
from PyQt5.QtGui import QPixmap, QFont, QPalette, QColor
# QPixmap: 图片加载与显示 ｜ QFont: 字体 ｜ QPalette: 调色板 ｜ QColor: 颜色对象

# ---------- 项目内模块 ----------
from config import COLORS, FONTS  # 全局配色和字体


# ============================================================================
#  LRC 歌词解析器
# ============================================================================
class LrcParser:
    """
    .lrc 歌词文件解析器。

    解析逻辑：
      1. 按行读取 .lrc 文件，用正则 TIME_TAG_PATTERN 提取 [mm:ss.xx] 格式的时间标签。
      2. 支持同一行有多个时间标签（如 [00:15.50][01:30.00]重复歌词），每个标签生成一条记录。
      3. 跳过纯元数据标签行（[ti:] [ar:] [al:] 等不以 [mm:ss.xx] 开头的行）。
      4. 支持 UTF-8 和 GBK 两种编码（国内 LRC 文件常见 GBK）。
      5. 最终返回按时间升序排列的 [(秒数, 歌词文本), ...] 列表。
    """

    # 预编译正则：匹配 [分:秒.百分秒] 格式，百分秒支持 2 位或 3 位
    TIME_TAG_PATTERN = re.compile(r'\[(\d{2}):(\d{2})\.(\d{2,3})\]')

    @classmethod
    def parse_file(cls, lrc_path: str) -> List[Tuple[float, str]]:
        """
        解析 .lrc 文件，返回排序后的歌词列表。

        Args:
            lrc_path: .lrc 文件路径

        Returns:
            List[Tuple[float, str]]: [(秒数, 歌词文本), ...]，按时间升序排列。
            文件不存在或编码错误时返回空列表。
        """
        if not lrc_path or not os.path.isfile(lrc_path):
            return []  # 文件不存在，返回空

        lines = []
        try:
            # 优先 UTF-8 编码（现代标准）
            with open(lrc_path, "r", encoding="utf-8") as f:
                raw_lines = f.readlines()
        except UnicodeDecodeError:
            # UTF-8 失败则尝试 GBK（国内部分文件编码）
            try:
                with open(lrc_path, "r", encoding="gbk") as f:
                    raw_lines = f.readlines()
            except Exception:
                return []  # 两种编码都失败

        # 逐行解析
        for raw in raw_lines:
            raw = raw.strip()
            if not raw:
                continue  # 跳过空行

            # 找到该行中所有时间标签
            matches = list(cls.TIME_TAG_PATTERN.finditer(raw))
            if not matches:
                continue  # 没有时间标签 → 元数据行/无效行，跳过

            # 去掉所有时间标签后剩余的纯歌词文本
            text = cls.TIME_TAG_PATTERN.sub("", raw).strip()
            if not text:
                continue  # 纯时间标签没有文本（极少数情况），跳过

            # 每个时间标签生成一条独立的歌词记录
            for m in matches:
                minutes = int(m.group(1))           # 分钟数
                seconds = int(m.group(2))           # 秒数
                cs_str = m.group(3)                 # 百分秒字符串（2 或 3 位）
                # 统一处理：2 位作为百分秒，3 位除以 10
                cs_val = int(cs_str) if len(cs_str) == 2 else int(cs_str) / 10.0
                total = minutes * 60 + seconds + cs_val / 100.0  # 总秒数
                lines.append((round(total, 2), text))  # 保留 2 位小数

        lines.sort(key=lambda x: x[0])  # 按时间升序排列
        return lines

    @classmethod
    def parse_text(cls, text: str) -> List[Tuple[float, str]]:
        """直接解析 LRC 文本内容（用于测试或从网络获取的歌词字符串）。"""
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
      │    封面卡片          │ ← 圆角粉边框 + 浅粉底
      │  ╭──────────────╮  │
      │  │   🎵 封面图   │  │ ← 200x200 缩略图
      │  ╰──────────────╯  │
      │   歌名 — 歌手       │
      ├────────────────────┤
      │    歌词滚动区        │ ← QScrollArea
      │   ... 小字灰粉 ...  │
      │   大字粉色 ∙ 当前行   │ ← 18px 粉色粗体 ★高亮
      │   ... 小字灰粉 ...  │
      │   ... 更小灰粉 ...  │ ← 渐变弱化远距离行
      └────────────────────┘
    """

    # 渐变范围常量：当前行前后各 4 行使用不同的字号/颜色
    FADE_RANGE = 4

    def __init__(self, parent: Optional[QWidget] = None):
        """初始化歌词组件。"""
        super().__init__(parent)

        # 内部数据状态
        self._lyrics: List[Tuple[float, str]] = []    # [(秒数, 文本), ...] 歌词数据
        self._lyric_labels: List[QLabel] = []          # 歌词 QLabel 列表（用于高亮刷新）
        self._current_line: int = -1                   # 当前高亮行索引（-1 表示无）

        self._init_ui()       # 搭建布局
        self._apply_style()   # 应用粉白 QSS

    # ========================  UI 搭建  ========================

    def _init_ui(self) -> None:
        """构建封面卡片 + 歌词滚动区域。"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 12, 10, 12)  # 内边距
        layout.setSpacing(10)                      # 子控件间距

        # ---- 区域标题 ----
        self.panel_title = QLabel("🎤 歌词 & 封面", self)
        self.panel_title.setAlignment(Qt.AlignCenter)
        self.panel_title.setFixedHeight(32)
        layout.addWidget(self.panel_title)

        # ---- 封面卡片容器（QFrame 实现圆角卡片效果）----
        cover_card = QFrame(self)
        cover_card.setObjectName("coverCard")       # 通过 objectName 做 CSS 选择器
        cover_card.setFixedHeight(260)              # 封面卡片总高度
        card_layout = QVBoxLayout(cover_card)
        card_layout.setContentsMargins(20, 12, 20, 12)
        card_layout.setSpacing(8)

        # 封面图片（QLabel + QPixmap，200x200）
        self.cover_label = QLabel(self)
        self.cover_label.setFixedSize(200, 200)
        self.cover_label.setAlignment(Qt.AlignCenter)
        cv_wrapper = QVBoxLayout()
        cv_wrapper.setAlignment(Qt.AlignCenter)     # 居中放置封面
        cv_wrapper.addWidget(self.cover_label)
        card_layout.addLayout(cv_wrapper)

        # 歌曲名信息行
        self.song_info_label = QLabel("", self)
        self.song_info_label.setAlignment(Qt.AlignCenter)
        self.song_info_label.setFixedHeight(24)
        card_layout.addWidget(self.song_info_label)

        layout.addWidget(cover_card)

        # ---- 歌词滚动区域 ----
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)                      # 内容自适应
        self.scroll_area.setFrameShape(QFrame.NoFrame)                  # 无边框
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # 隐藏水平滚动条

        # 歌词内容容器（放在 scroll_area 内部）
        self.lyric_container = QWidget()
        self.lyric_container.setObjectName("lyricContainer")
        self.lyric_layout = QVBoxLayout(self.lyric_container)
        self.lyric_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)  # 歌词从上往下排列，居中
        self.lyric_layout.setContentsMargins(12, 40, 12, 40)           # 上下留空，首尾歌词不至于贴边
        self.lyric_layout.setSpacing(10)                                # 行间距

        # 默认占位文字（播放前显示）
        self._placeholder_label = QLabel("等待播放...", self.lyric_container)
        self._placeholder_label.setAlignment(Qt.AlignCenter)
        self.lyric_layout.addWidget(self._placeholder_label)

        self.scroll_area.setWidget(self.lyric_container)
        layout.addWidget(self.scroll_area, stretch=1)  # 歌词区域占满剩余空间

    def _apply_style(self) -> None:
        """应用粉白少女风 QSS 样式。"""
        self.setStyleSheet(f"""
            LyricDisplayWidget {{
                background-color: {COLORS.BG_MEDIUM};         /* 纯白背景 */
                border-left: 2px solid {COLORS.BG_LIGHT};     /* 左边淡粉分隔线 */
            }}
            #coverCard {{
                background-color: {COLORS.BG_DARK};           /* 浅粉底卡片 */
                border: 2px solid {COLORS.PRIMARY_PINK_LIGHT}; /* 淡粉边框 */
                border-radius: 16px;                          /* 大圆角 */
            }}
            #lyricContainer {{
                background-color: transparent;                /* 透明，继承父背景 */
            }}
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background: transparent;                      /* 滚动条轨道透明 */
                width: 6px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: {COLORS.PRIMARY_PINK_LIGHT};      /* 手柄淡粉色 */
                border-radius: 3px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {COLORS.PRIMARY_PINK};            /* 悬停变玫红 */
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;                                  /* 隐藏箭头 */
            }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;                      /* 翻页区域透明 */
            }}
        """)

        # 面板标题：粉色粗体
        self.panel_title.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(16, bold=True)}; border: none;"
        )
        # 歌曲信息行
        self.song_info_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(13, bold=True)}; border: none;"
        )

    # ========================  公开方法（供 main.py 调用） ========================

    def load_lyrics(self, song: dict) -> None:
        """
        加载新歌的歌词和封面。由播放器 playback_started 信号驱动。

        Args:
            song: SongDict —— 从 lrc_path 读取歌词、从 cover_path 读取封面。

        流程：
          1. 更新歌名-歌手信息行
          2. 加载专辑封面图（含占位）
          3. 解析 LRC 文件并重建歌词 QLabel 列表
        """
        title = song.get("title", "未知")
        artist = song.get("artist", "未知")
        self.song_info_label.setText(f"{title} — {artist}")

        # 加载封面
        cover_path = song.get("cover_path", "")
        self._load_cover(cover_path)

        # 解析歌词
        lrc_path = song.get("lrc_path", "")
        self._lyrics = LrcParser.parse_file(lrc_path)
        self._current_line = -1           # 重置高亮行为初始状态
        self._rebuild_lyric_labels()      # 重建歌词 QLabel

    def highlight_line(self, seconds: int) -> None:
        """
        根据当前播放秒数高亮对应的歌词行。由 position_changed 信号驱动，每 100ms 调用一次。

        Args:
            seconds: 当前播放秒数

        高亮策略（渐变效果）：
          - 当前行：18px 粉色粗体（最醒目）
          - 距离 1 行：15px 正文字色
          - 距离 2 行：13px 正文字色
          - 距离 3 行：12px 灰粉色
          - 距离 4+ 行：11px 灰粉色（最弱）

        性能优化：仅当目标行变化时才刷新标签样式，避免 100ms 重绘上百个 QLabel。
        """
        if not self._lyrics or not self._lyric_labels:
            return  # 没有歌词或标签未构建，跳过

        # 二分查找思想：找到最后一个 t <= seconds 的行
        target_line = -1
        for i, (t, _) in enumerate(self._lyrics):
            if t <= seconds:
                target_line = i
            else:
                break  # 时间已超过当前播放位置，提前退出

        if target_line == self._current_line:
            return  # 行号未变化，跳过刷新（性能优化）

        # 遍历所有歌词标签，根据与 target_line 的距离刷新样式
        total = len(self._lyric_labels)
        for i, label in enumerate(self._lyric_labels):
            dist = abs(i - target_line)             # 到当前行的距离
            is_current = (dist == 0)                # 是否就是当前行
            self._apply_lyric_style(label, dist, is_current)

        # 将当前播放行滚动到视野中央
        if target_line >= 0 and target_line < total:
            target_widget = self._lyric_labels[target_line]
            # 动态计算 viewport 高度，使当前行始终居中
            vp_height = self.scroll_area.viewport().height()
            self.scroll_area.ensureWidgetVisible(target_widget, 80, vp_height // 2)

        self._current_line = target_line  # 记录新行号

    def clear_lyrics(self) -> None:
        """清空歌词和封面。由播放器 playback_stopped 信号驱动。"""
        self._lyrics = []
        self._current_line = -1
        self.song_info_label.setText("")

        # 清除封面
        self.cover_label.clear()
        self.cover_label.setText("🎵")
        self.cover_label.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; "
            f"{FONTS.get_font(36)}; border: none; "
            f"background-color: transparent;"
        )

        self._rebuild_lyric_labels()  # 重建占位标签

    # ========================  内部方法  ========================

    def _load_cover(self, cover_path: str) -> None:
        """
        加载专辑封面图。有图则缩放并圆角显示；无图则显示虚线圆形容器占位。

        Args:
            cover_path: 封面图绝对路径
        """
        if cover_path and os.path.isfile(cover_path):
            pixmap = QPixmap(cover_path)   # 从文件加载图片
            if not pixmap.isNull():
                # 缩放至 200x200 保持比例，使用平滑变换消除锯齿
                scaled = pixmap.scaled(
                    200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.cover_label.setPixmap(scaled)
                self.cover_label.setStyleSheet("border: none; border-radius: 12px;")
                return

        # 无封面 → 精美占位容器（虚线圆形边框）
        self.cover_label.clear()
        self.cover_label.setText("🎵\n暂无封面")
        self.cover_label.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK_LIGHT}; "
            f"{FONTS.get_font(16)}; "
            f"background-color: {COLORS.BG_MEDIUM}; "
            f"border: 3px dashed {COLORS.PRIMARY_PINK_LIGHT}; "  # 虚线边框
            f"border-radius: 100px;"                                # 圆形
        )

    def _apply_lyric_style(self, label: QLabel, distance: int, is_current: bool) -> None:
        """
        根据与当前行的距离应用渐变样式。

        距离 0（当前行）：18px 粉色粗体 ← 最醒目
        距离 1      ：15px 正文色
        距离 2      ：13px 正文色
        距离 3      ：12px 灰粉色
        距离 4+     ：11px 灰粉色 ← 最弱
        """
        if is_current:
            label.setStyleSheet(
                f"color: {COLORS.PRIMARY_PINK}; "
                f"{FONTS.get_font(18, bold=True)}; "
                f"border: none;"
            )
        elif distance <= 1:
            label.setStyleSheet(
                f"color: {COLORS.TEXT_PRIMARY}; "
                f"{FONTS.get_font(15)}; "
                f"border: none;"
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
        """
        根据 self._lyrics 数据批量重建歌词 QLabel。
        先删除所有旧标签（防止内存泄漏），再逐行创建新标签。

        无歌词时显示"💿 纯音乐，请欣赏 🎼"粉色占位。
        """
        # 删除旧标签（先 deleteLater 防止残留）
        for label in self._lyric_labels:
            label.deleteLater()
        self._lyric_labels.clear()

        # 删除占位标签
        if self._placeholder_label:
            self._placeholder_label.deleteLater()
            self._placeholder_label = None

        # 无歌词 → 显示纯音乐占位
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

        # 有歌词 → 逐行创建 QLabel，默认最弱样式（后续 highlight_line 自动更新）
        for _, text in self._lyrics:
            label = QLabel(text, self.lyric_container)
            label.setAlignment(Qt.AlignCenter)       # 文字居中
            label.setWordWrap(True)                  # 长歌词自动换行
            label.setStyleSheet(
                f"color: {COLORS.TEXT_SECONDARY}; "  # 初始灰粉色（最弱）
                f"{FONTS.get_font(11)}; "
                f"border: none;"
            )
            self.lyric_layout.addWidget(label)
            self._lyric_labels.append(label)


# ============================================================================
#  独立运行测试（python lyric_display.py 即可运行）
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # 粉白主题调色板
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = LyricDisplayWidget()
    w.setMinimumWidth(280)
    w.setWindowTitle("歌词/封面 — 独立测试")

    # 构造测试LRC内容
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

    # 写入临时 LRC 文件
    import tempfile
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".lrc", delete=False, encoding="utf-8")
    tmp.write(test_lrc)
    tmp.close()

    test_song = {"title": "晴天", "artist": "周杰伦", "lrc_path": tmp.name, "cover_path": ""}
    w.load_lyrics(test_song)

    # 模拟播放进度：每 500ms 前进 1 秒
    seconds = [0]
    def simulate():
        seconds[0] += 1
        w.highlight_line(seconds[0])
        if seconds[0] > 90:
            timer.stop()
            os.unlink(tmp.name)  # 清理临时文件

    timer = QTimer()
    timer.timeout.connect(simulate)
    timer.start(500)

    w.show()
    sys.exit(app.exec_())
