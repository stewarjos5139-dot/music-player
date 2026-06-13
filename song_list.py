"""
===============================================================================
  中间歌曲列表  song_list.py  —  樱韵乐盒音乐播放器
  ===============================================================================
  职责：
    1. 以表格形式展示歌曲信息：序号、歌名、歌手、专辑、时长。
    2. 用户点击某行时发射 song_clicked(dict) 信号触发播放。
    3. 高亮当前正在播放的歌曲行（淡粉色背景）。
    4. 支持按关键词筛选歌曲（配合顶部搜索框实时搜索）。

  信号约定：
    song_clicked = pyqtSignal(dict)
      参数：被点击歌曲的 SongDict。

  作者：3号 — 陈沫然
===============================================================================
"""

# ---------- 标准库 ----------
import sys                        # sys.exit() for standalone test
from typing import Optional       # 类型提示

# ---------- PyQt5 GUI 控件 ----------
from PyQt5.QtWidgets import (
    QWidget,           # 基础窗口部件
    QVBoxLayout,       # 垂直布局
    QTableWidget,      # 表格控件（核心展示组件）
    QTableWidgetItem,  # 表格单元格
    QHeaderView,       # 表头（列宽控制）
    QAbstractItemView, # 表格交互行为（整行选中、单行选择等）
    QLabel,            # 文本标签（标题栏、计数栏）
    QApplication,      # Qt 应用实例（独立测试用）
)
from PyQt5.QtCore import pyqtSignal, Qt     # pyqtSignal: 自定义信号；Qt: 对齐/角色常量
from PyQt5.QtGui import QColor, QBrush, QFont  # QColor: 行背景色；QBrush: 画刷；QFont: 字体

# ---------- 项目内模块 ----------
from config import COLORS, FONTS  # 全局配色和字体


class SongListWidget(QWidget):
    """
    中间歌曲列表组件。
    使用 QTableWidget 展示歌曲，5 列：序号 | 歌名 | 歌手 | 专辑 | 时长。
    """

    # ⚠️ 核心信号：用户点击歌曲行时发射
    song_clicked = pyqtSignal(dict)

    # ---- 列索引常量（魔法数字集中管理）----
    COL_NUM = 0       # 序号列
    COL_TITLE = 1     # 歌名列
    COL_ARTIST = 2    # 歌手列
    COL_ALBUM = 3     # 专辑列
    COL_DURATION = 4  # 时长列

    def __init__(self, parent: Optional[QWidget] = None):
        """初始化表格：创建 UI + 应用样式 + 初始化数据。"""
        super().__init__(parent)

        # 内部数据状态
        self._songs: list = []                          # 全部歌曲数据（SongDict 列表，不随搜索变化）
        self._filtered: list = []                       # 筛选后的歌曲数据（搜索时动态变化）
        self._current_song_id: Optional[int] = None     # 当前播放歌曲的 ID（用于高亮判断）
        self._highlight_row: int = -1                   # 当前高亮的行号（-1 表示无）

        self._init_ui()      # 搭建表格布局
        self._apply_style()  # 应用粉白少女风 QSS

    # ======================== UI 搭建 ========================

    def _init_ui(self) -> None:
        """构建表格界面：标题栏 + 表格 + 底部计数。"""
        # 根布局：垂直排列
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 8, 4, 8)  # 左/上/右/下 内边距
        layout.setSpacing(4)                   # 子控件间距

        # ---- 标题栏 ----
        self.title_label = QLabel("📋 歌曲列表", self)
        self.title_label.setFixedHeight(34)    # 固定高度不被拉伸
        layout.addWidget(self.title_label)

        # ---- 歌曲表格（核心控件）----
        self.table = QTableWidget(self)
        self.table.setColumnCount(5)           # 5 列
        self.table.setHorizontalHeaderLabels(["#", "歌名", "歌手", "专辑", "时长"])

        # 表格交互行为设置
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)    # 点击时整行选中
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)   # 单选模式
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)     # 禁止编辑单元格
        self.table.setShowGrid(False)                                     # 隐藏网格线
        self.table.verticalHeader().setVisible(False)                     # 隐藏行号列

        # 列宽设置：序号和时长固定宽度，歌名/歌手/专辑弹性拉伸
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(self.COL_NUM, QHeaderView.Fixed)       # 序号：固定宽度
        header.setSectionResizeMode(self.COL_TITLE, QHeaderView.Stretch)   # 歌名：弹性拉伸
        header.setSectionResizeMode(self.COL_ARTIST, QHeaderView.Stretch)  # 歌手：弹性拉伸
        header.setSectionResizeMode(self.COL_ALBUM, QHeaderView.Stretch)   # 专辑：弹性拉伸
        header.setSectionResizeMode(self.COL_DURATION, QHeaderView.Fixed)  # 时长：固定宽度
        self.table.setColumnWidth(self.COL_NUM, 60)        # 序号列宽 60px
        self.table.setColumnWidth(self.COL_DURATION, 85)   # 时长列宽 85px

        # 连接点击事件 → 发射 song_clicked 信号
        self.table.cellClicked.connect(self._on_cell_clicked)

        layout.addWidget(self.table, stretch=1)  # stretch=1：占满剩余空间

        # ---- 底部状态标签（显示"共 N 首歌曲"）----
        self.count_label = QLabel("共 0 首歌曲", self)
        self.count_label.setFixedHeight(26)
        layout.addWidget(self.count_label)

    def _apply_style(self) -> None:
        """应用粉白少女风 QSS 样式。"""
        self.setStyleSheet(f"""
            SongListWidget {{
                background-color: {COLORS.BG_MEDIUM};   /* 纯白背景 */
            }}
            QLabel {{
                color: {COLORS.TEXT_PRIMARY};           /* 深紫褐色文字 */
                {FONTS.get_font(15, bold=True)}
            }}
            QTableWidget {{
                background-color: {COLORS.BG_MEDIUM};   /* 表格底色纯白 */
                color: {COLORS.TEXT_PRIMARY};
                border: 1px solid {COLORS.BG_LIGHT};
                gridline-color: {COLORS.BG_LIGHT};      /* 网格线淡粉色 */
                {FONTS.get_font(14)}
                alternate-background-color: {COLORS.BG_LIGHT};  /* 交替行淡粉（备用） */
            }}
            QTableWidget::item {{
                padding: 4px 8px;
                border-bottom: 1px solid {COLORS.BG_LIGHT};
            }}
            QTableWidget::item:hover {{
                background-color: {COLORS.PRIMARY_PINK_LIGHT};  /* 悬停行淡粉高亮 */
            }}
            QTableWidget::item:selected {{
                background-color: {COLORS.PRIMARY_PINK};        /* 选中行玫红 */
                color: #FFFFFF;                                  /* 选中时白色文字 */
            }}
            QHeaderView::section {{
                background-color: {COLORS.BG_DARK};             /* 表头浅粉底 */
                color: {COLORS.TEXT_PRIMARY};
                padding: 6px 8px;
                border: none;
                border-bottom: 2px solid {COLORS.PRIMARY_PINK}; /* 表头底部玫红分隔线 */
                {FONTS.get_font(15, bold=True)}
            }}
            QScrollBar:vertical {{
                background: {COLORS.BG_DARK};                   /* 滚动条轨道 */
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {COLORS.PRIMARY_PINK_LIGHT};        /* 滚动条手柄淡粉 */
                border-radius: 4px;
                min-height: 40px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {COLORS.PRIMARY_PINK};              /* 悬停时变玫红 */
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;   /* 隐藏滚动条上下箭头 */
            }}
        """)

    # ======================== 事件处理 ========================

    def _on_cell_clicked(self, row: int, col: int) -> None:
        """
        用户点击表格某行时触发。
        从 _filtered 列表中取出对应行的 SongDict，发射 song_clicked 信号。

        Args:
            row: 被点击的行号（0-based）
            col: 被点击的列号（忽略，整行选中）
        """
        if row < 0 or row >= len(self._filtered):  # 越界保护
            return

        song = self._filtered[row]                 # 从筛选列表中取出对应歌曲
        if song:
            self.song_clicked.emit(song)

    # ======================== 公开方法（供 main.py 调用）========================

    def load_songs(self, songs: list) -> None:
        """
        加载歌曲列表数据。由 main.py 在扫描本地音乐后或切换歌单时调用。

        Args:
            songs: SongDict 列表（全量数据，不含筛选）
        """
        self._songs = songs                  # 保存全量数据（搜索时不变）
        self._filtered = list(songs)         # 初始：筛选列表 = 全量列表
        self._refresh_table()                # 重绘表格

    def highlight_current_song(self, song: dict) -> None:
        """
        高亮当前正在播放的歌曲行。由 main.py 在 playback_started 时调用。

        Args:
            song: 当前播放的 SongDict
        """
        song_id = song.get("id")            # 通过 id 匹配（而非索引）
        self._current_song_id = song_id

        # 先取消所有旧高亮
        self.clear_highlight()

        # 在筛选后的列表中查找匹配的行
        for row, s in enumerate(self._filtered):
            if s.get("id") == song_id:
                self._highlight_row = row
                # 将该行的每一列都设置为淡粉色背景
                for col in range(self.table.columnCount()):
                    item = self.table.item(row, col)
                    if item:
                        item.setBackground(QColor(COLORS.PRIMARY_PINK_LIGHT))  # 淡粉
                        item.setForeground(QColor(COLORS.TEXT_PRIMARY))         # 深紫褐文字
                # 滚动表格使高亮行可见（居中显示）
                self.table.scrollToItem(
                    self.table.item(row, 0),
                    QAbstractItemView.PositionAtCenter,
                )
                break

    def clear_highlight(self) -> None:
        """取消所有行的高亮。由 main.py 在 playback_stopped 或切换歌曲时调用。"""
        if self._highlight_row >= 0:
            # 将之前高亮行恢复为默认背景色
            for col in range(self.table.columnCount()):
                item = self.table.item(self._highlight_row, col)
                if item:
                    bg = QColor(COLORS.BG_MEDIUM)          # 恢复纯白背景
                    item.setBackground(bg)
                    item.setForeground(QColor(COLORS.TEXT_PRIMARY))  # 恢复深紫褐文字
        self._highlight_row = -1  # 重置高亮行标记

    def filter_songs(self, keyword: str) -> None:
        """
        按歌名/歌手筛选歌曲列表。由 main.py 在接收搜索框信号时调用。

        Args:
            keyword: 搜索关键词。空字符串恢复显示全部歌曲。

        实现：不区分大小写匹配歌名和歌手字段，生成新的 _filtered 列表后重绘。
        """
        kw = keyword.strip().lower()        # 去首尾空格并转小写
        if not kw:
            self._filtered = list(self._songs)  # 空关键词 → 恢复全部
        else:
            # 列表推导式：满足条件的歌曲保留
            self._filtered = [
                s for s in self._songs
                if kw in s.get("title", "").lower()        # 匹配歌名
                or kw in s.get("artist", "").lower()        # 匹配歌手
            ]
        self._refresh_table()  # 重绘表格

    # ======================== 内部方法 ========================

    def _refresh_table(self) -> None:
        """
        根据 _filtered 数据重新绘制表格。
        清除旧行并逐行填充 5 列数据（序号/歌名/歌手/专辑/时长）。
        """
        self.table.setRowCount(0)                    # 清除所有旧行
        self.table.setRowCount(len(self._filtered))  # 设置新行数

        for row, song in enumerate(self._filtered):
            # 列 0：序号（从 1 开始）
            num_item = QTableWidgetItem(str(row + 1))
            num_item.setTextAlignment(Qt.AlignCenter)  # 居中对齐
            num_item.setData(Qt.UserRole, song)        # 将 SongDict 绑定到首列
            self.table.setItem(row, self.COL_NUM, num_item)

            # 列 1：歌名
            title_item = QTableWidgetItem(song.get("title", "未知"))
            self.table.setItem(row, self.COL_TITLE, title_item)

            # 列 2：歌手
            artist_item = QTableWidgetItem(song.get("artist", "未知"))
            self.table.setItem(row, self.COL_ARTIST, artist_item)

            # 列 3：专辑
            album_item = QTableWidgetItem(song.get("album", "未知"))
            self.table.setItem(row, self.COL_ALBUM, album_item)

            # 列 4：时长（秒 → mm:ss 或 --:--）
            dur = song.get("duration", 0)
            if dur > 0:
                m, s = divmod(dur, 60)               # 分钟和秒
                dur_text = f"{m:02d}:{s:02d}"         # 如 "04:29"
            else:
                dur_text = "--:--"                    # 未知时长占位
            dur_item = QTableWidgetItem(dur_text)
            dur_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, self.COL_DURATION, dur_item)

            # 设置行高为 42px
            self.table.setRowHeight(row, 42)

        # 更新底部计数
        self.count_label.setText(f"共 {len(self._filtered)} 首歌曲")


# ============================================================================
#  独立运行测试（python song_list.py 即可运行）
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # 设置粉白主题调色板
    from PyQt5.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))        # 主背景
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    palette.setColor(QPalette.Base, QColor(COLORS.BG_MEDIUM))        # 表格底色
    palette.setColor(QPalette.Text, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = SongListWidget()
    w.setMinimumWidth(500)
    w.setWindowTitle("歌曲列表 — 独立测试")

    # 构造测试数据
    test_songs = [
        {"id": 1, "title": "晴天", "artist": "周杰伦", "album": "叶惠美", "duration": 269,
         "file_path": "", "lrc_path": "", "cover_path": ""},
        {"id": 2, "title": "七里香", "artist": "周杰伦", "album": "七里香", "duration": 299,
         "file_path": "", "lrc_path": "", "cover_path": ""},
        {"id": 3, "title": "光年之外", "artist": "邓紫棋", "album": "光年之外", "duration": 235,
         "file_path": "", "lrc_path": "", "cover_path": ""},
        {"id": 4, "title": "十年", "artist": "陈奕迅", "album": "黑白灰", "duration": 205,
         "file_path": "", "lrc_path": "", "cover_path": ""},
        {"id": 5, "title": "稻香", "artist": "周杰伦", "album": "魔杰座", "duration": 223,
         "file_path": "", "lrc_path": "", "cover_path": ""},
    ]
    w.load_songs(test_songs)

    def on_song_clicked(song):
        """测试信号：点击歌曲时高亮该行并打印信息。"""
        print(f"[测试] 点击了歌曲: {song.get('title')} — {song.get('artist')}")
        w.highlight_current_song(song)

    w.song_clicked.connect(on_song_clicked)
    w.show()
    sys.exit(app.exec_())
