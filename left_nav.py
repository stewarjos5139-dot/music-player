"""
===============================================================================
  左侧欢迎语 & 播放列表面板  left_nav.py  —  樱韵乐盒音乐播放器
  ===============================================================================
  职责：
    1. 顶部显示欢迎语 + 装饰信息（"樱韵乐盒"可动态更新为当前播放歌曲）。
    2. 显示当前播放列表（正在播放的歌曲 + 队列中的歌曲）。
    3. 点击播放列表中的歌曲时发射 song_requested(dict) 信号，由 main.py 接管播放。

  信号约定：
    song_requested = pyqtSignal(dict)
      参数：被点击歌曲的 SongDict。

  公开方法：
    update_playlist(songs, current_index)  → 刷新播放列表显示，current_index 指向的歌加 ▶ 标记
    set_now_playing(song_dict)             → 更新"正在聆听"区域，展示歌曲名和歌手
    set_mode_text(text)                   → 更新底部统计栏的播放模式文字

  作者：1号 — 张涵博（总架构师）
===============================================================================
"""

# ---------- 标准库 ----------
import sys                        # sys.exit() for standalone test
from typing import Optional       # 类型提示：Optional[int] 表示可为 None

# ---------- PyQt5 GUI 控件 ----------
from PyQt5.QtWidgets import (
    QWidget,           # 所有 UI 控件的基类
    QVBoxLayout,       # 垂直布局管理器
    QListWidget,       # 列表控件（播放队列展示）
    QListWidgetItem,   # 列表中的单项
    QLabel,            # 文本标签（标题、欢迎语、状态）
    QFrame,            # 框形容器（欢迎语卡片、分隔线）
    QApplication,      # Qt 应用实例（独立测试用）
)
from PyQt5.QtCore import pyqtSignal, Qt  # pyqtSignal: 自定义信号；Qt: 对齐/标志常量
from PyQt5.QtGui import QFont, QColor    # QFont: 字体；QColor: 颜色（setBackground 用）

# ---------- 项目内模块 ----------
from config import COLORS, FONTS  # 全局配色方案和字体工具


class LeftNavigationPanel(QWidget):#继承 QWidget（它就是一个可放入 main.py splitter 的 UI 组件）
    """
    左侧面板：欢迎语 + 播放列表。

    布局结构（从上到下）：
      ┌────────────────────┐
      │   💖 樱韵乐盒       │  ← 大标题（粉色粗体）
      │   欢迎来到音乐世界    │  ← 欢迎词（播放时切换为"正在聆听"）
      │   享受每一刻的旋律    │  ← 副标题（播放时切换为《歌名》— 歌手）
      │  ─────────────────  │  ← 水平分隔线
      │   🎵 播放列表       │  ← 播放列表标题
      │   1. ▶ 当前歌曲     │  ← 粉色背景标记正在播放
      │   2.   下一首        │
      │   3.   再下一首      │
      │   ...               │
      │  共 N 首 | 模式: xxx │  ← 底部统计栏
      └────────────────────┘
    """

    # ⚠️ 核心信号：用户点击播放列表中的歌曲时发射
    # 参数：被点击歌曲的完整 SongDict，main.py 收到后调用 player.play()
    song_requested = pyqtSignal(dict)

    def __init__(self, parent: Optional[QWidget] = None):#传main.py的self
        """初始化面板：创建 UI 控件 + 应用样式 + 设置默认状态。"""
        super().__init__(parent)                         # 调用 QWidget 构造函数

        # 内部状态
        self._current_song_id: Optional[int] = None      # 当前播放歌曲的 id（用于高亮判断）
        self._mode_text: str = "顺序播放"                 # 播放模式文字（默认值，main.py 会更新）

        self._init_ui()    # 搭建布局和控件
        self._apply_style()  # 应用粉白少女风 QSS 样式

    # ======================== UI 搭建 ========================

    def _init_ui(self) -> None:
        """构建左侧面板界面：欢迎语卡片 + 分隔线 + 播放列表 + 统计栏。"""
        # 根布局：垂直排列
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 12, 10, 12)  # 左/上/右/下 内边距
        layout.setSpacing(8)                       # 子控件之间的间距

        # ======== 欢迎语区域（QFrame 包裹）========
        welcome_frame = QFrame(self)#父控件是 self（LeftNavigationPanel），以便继承背景色
        welcome_frame.setFrameShape(QFrame.NoFrame)  # 无边框样式（纯背景色）

        wf_layout = QVBoxLayout(welcome_frame)
        wf_layout.setContentsMargins(8, 12, 8, 12)
        wf_layout.setSpacing(6)

        # 大标题：粉色粗体，22px
        self.welcome_title = QLabel("💖 樱韵乐盒", welcome_frame)
        self.welcome_title.setAlignment(Qt.AlignCenter)#水平垂直居中

        # 欢迎语：播放时切换为"正在聆听"
        self.welcome_label = QLabel("欢迎来到音乐世界 🎀", welcome_frame)
        self.welcome_label.setAlignment(Qt.AlignCenter)#水平垂直居中
        self.welcome_label.setWordWrap(True)  # 文字过长时自动换行

        # 副标题：播放时切换为《歌名》— 歌手
        self.welcome_sub = QLabel("享受每一刻的美好旋律 ✨", welcome_frame)
        self.welcome_sub.setAlignment(Qt.AlignCenter)

        # 三个标签按序加入欢迎语卡片
        wf_layout.addWidget(self.welcome_title)
        wf_layout.addWidget(self.welcome_label)
        wf_layout.addWidget(self.welcome_sub)

        layout.addWidget(welcome_frame)

        # ======== 分隔线（水平线）========
        sep = QFrame(self)
        sep.setFrameShape(QFrame.HLine)  # 水平线样式
        sep.setFixedHeight(2)            # 仅 2px 高，纯装饰
        layout.addWidget(sep)

        # ======== 播放列表区域 ========
        playlist_header = QLabel("🎵 播放列表", self)
        playlist_header.setFixedHeight(30)  # 固定高度，不被拉伸
        layout.addWidget(playlist_header)

        # 歌曲队列列表：QListWidget 展示播放队列
        self.playlist_widget = QListWidget(self)
        # 点击列表项时发射 song_requested 信号
        self.playlist_widget.itemClicked.connect(self._on_playlist_item_clicked)
        layout.addWidget(self.playlist_widget, stretch=1)  # stretch=1 表示占用剩余空间

        # ======== 底部统计栏 ========
        self.stats_label = QLabel("", self)           # 初始为空，加载列表后显示"共 N 首 | 模式: xxx"
        self.stats_label.setAlignment(Qt.AlignCenter)  # 文字居中
        self.stats_label.setFixedHeight(28)
        layout.addWidget(self.stats_label)

    def _item_size(self):
        """统一的列表项尺寸：宽自适应(0)，高 40px。"""
        from PyQt5.QtCore import QSize
        return QSize(0, 40)

    def _apply_style(self) -> None:
        """应用粉白少女风 QSS 样式。使用全局 COLORS 和 FONTS 常量确保统一。"""
        # 面板全局样式：白色背景、淡粉右边框
        self.setStyleSheet(f"""
            LeftNavigationPanel {{
                background-color: {COLORS.BG_MEDIUM};
                border-right: 2px solid {COLORS.BG_LIGHT};
            }}
            QFrame {{
                background-color: transparent;   /* 框架透明，继承父背景 */
            }}
            QLabel {{
                color: {COLORS.TEXT_PRIMARY};    /* 深紫褐色文字 */
            }}
            QListWidget {{
                background-color: transparent;   /* 列表透明背景 */
                color: {COLORS.TEXT_PRIMARY};
                border: none;
                outline: none;                   /* 去除焦点虚线框 */
                {FONTS.get_font(13)}
            }}
            QListWidget::item {{
                padding: 4px 8px;
                border-radius: 4px;
                border-bottom: 1px solid {COLORS.BG_LIGHT};  /* 每项底部分隔线 */
            }}
            QListWidget::item:hover {{
                background-color: {COLORS.BG_LIGHT};          /* 悬停高亮淡粉 */
            }}
            QListWidget::item:selected {{
                background-color: {COLORS.PRIMARY_PINK_LIGHT}; /* 选中淡粉高亮 */
                color: {COLORS.TEXT_PRIMARY};
            }}
        """)

        # 欢迎语区域的三个标签单独设置样式（覆盖面板通用 QLabel 样式）
        self.welcome_title.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(22, bold=True)}; border: none;"
        )  # 大标题：粉色 + 22px 粗体
        self.welcome_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(14)}; border: none;"
        )  # 欢迎词：深紫褐 + 14px
        self.welcome_sub.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; {FONTS.get_font(12)}; border: none;"
        )  # 副标题：灰粉 + 12px

    # ======================== 事件处理 ========================

    def _on_playlist_item_clicked(self, item: QListWidgetItem) -> None:
        """点击播放列表中的歌曲时，从 item 中取出绑定的 SongDict 并发射信号。
        main.py 在收到信号后调用 player.play(song) 触发播放。
        """
        song = item.data(Qt.UserRole)          # 取出之前绑定的完整 SongDict
        if song and isinstance(song, dict):     # 安全检查：确保是有效的字典
            self.song_requested.emit(song)

    # ======================== 公开方法 ========================

    def update_playlist(self, songs: list, current_index: int = -1) -> None:
        """
        刷新播放列表显示。由 main.py 在播放状态变化时调用。

        Args:
            songs: SongDict 列表（当前播放队列的全部歌曲）
            current_index: 当前正在播放的歌曲索引（-1 表示无，不标记任何行）
        """
        self.playlist_widget.clear()         # 清除旧列表项
        self._current_song_id = None         # 重置当前歌曲 id

        # 播放列表为空：显示占位文字
        if not songs:
            empty_item = QListWidgetItem("（播放列表为空）")
            empty_item.setFlags(Qt.NoItemFlags)  # 禁止选中/点击
            self.playlist_widget.addItem(empty_item)
            self.stats_label.setText("")
            return

        # 遍历播放队列，为每首歌创建列表项
        for i, song in enumerate(songs):
            title = song.get("title", "未知")    # 歌名
            artist = song.get("artist", "未知")  # 歌手
            dur = song.get("duration", 0)        # 时长（秒）

            # 格式化时长：秒 → mm:ss
            if dur > 0:
                m, s = divmod(dur, 60)           # 拆分分钟和秒
                dur_str = f" [{m}:{s:02d}]"      # 如 " [4:29]"
            else:
                dur_str = ""                      # 时长为 0 时不显示

            # 当前播放的歌曲加 ▶ 前缀；其他歌曲显示序号
            prefix = "▶  " if i == current_index else f"{i + 1}. "
            text = f"{prefix}{title} — {artist}{dur_str}"

            item = QListWidgetItem(text)          # 创建列表项
            item.setData(Qt.UserRole, song)       # 将完整 SongDict 绑定到 UserRole，点击时可取回
            item.setSizeHint(self._item_size())   # 设置固定高度 40px

            # 当前播放歌曲：粉色背景高亮
            if i == current_index:
                self._current_song_id = song.get("id")
                item.setBackground(QColor(COLORS.PRIMARY_PINK_LIGHT))  # 淡粉色背景

            self.playlist_widget.addItem(item)

        # 更新底部统计栏
        self.stats_label.setText(f"共 {len(songs)} 首  |  模式: {self._mode_text}")

    def set_mode_text(self, text: str) -> None:
        """由 main.py 在播放模式变化时调用，更新统计区的模式显示文字。
        如 "顺序播放" / "单曲循环" / "随机播放"。
        """
        self._mode_text = text
        # 如果当前播放列表已有内容，立即刷新统计栏
        if hasattr(self, 'playlist_widget') and self.playlist_widget.count() > 0:
            self.stats_label.setText(
                f"共 {self.playlist_widget.count()} 首  |  模式: {self._mode_text}"
            )

    def set_now_playing(self, song: dict) -> None:
        """
        更新欢迎语区域为当前播放信息。由 main.py 在 playback_started 时调用。

        Args:
            song: 当前播放的 SongDict
        """
        title = song.get("title", "未知")    # 取出歌名
        artist = song.get("artist", "未知")  # 取出歌手名
        self.welcome_label.setText(f"🎧 正在聆听")        # 欢迎词切换
        self.welcome_sub.setText(f"《{title}》— {artist}")  # 副标题显示当前歌曲


# ============================================================================
#  独立运行测试（python left_nav.py 即可运行）
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # 设置深色 Palette（独立测试时的粉白主题）
    from PyQt5.QtGui import QPalette, QColor
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))        # 主背景
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))  # 主文字
    palette.setColor(QPalette.Base, QColor(COLORS.BG_MEDIUM))        # 列表/输入框背景
    palette.setColor(QPalette.Text, QColor(COLORS.TEXT_PRIMARY))     # 文字色
    app.setPalette(palette)

    w = LeftNavigationPanel()
    w.setMinimumWidth(220)

    # 构造测试歌曲数据（完整的 SongDict）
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
    w.update_playlist(test_songs, current_index=0)  # 第 1 首标记为正在播放
    w.set_now_playing(test_songs[0])                # 切换欢迎语

    def on_song_requested(song):
        """测试信号接收：打印被点击的歌曲信息。"""
        print(f"[测试] 请求播放: {song.get('title')} — {song.get('artist')}")

    w.song_requested.connect(on_song_requested)  # 连接测试槽函数
    w.setWindowTitle("左侧面板 — 独立测试")
    w.show()
    sys.exit(app.exec_())
