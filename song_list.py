"""
===============================================================================
  中间歌曲列表  song_list.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 以表格形式展示歌曲信息：序号、歌名、歌手、专辑、时长。
    2. 用户点击某行时发射 song_clicked(dict) 信号触发播放。
    3. 高亮当前正在播放的歌曲行。
    4. 支持按关键词筛选歌曲（配合 6 号搜索框）。

  信号约定：
    song_clicked = pyqtSignal(dict)
      参数：被点击歌曲的 SongDict。

  作者：2号 — 陈沫然
===============================================================================
"""

import sys
from typing import Optional

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QLabel,
    QApplication,
)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QColor, QBrush, QFont

from config import COLORS, FONTS


class SongListWidget(QWidget):
    """
    中间歌曲列表组件。

    使用 QTableWidget 展示歌曲，列：序号 | 歌名 | 歌手 | 专辑 | 时长
    """

    # ⚠️ 核心信号：用户点击歌曲行时发射
    song_clicked = pyqtSignal(dict)

    # 列索引常量
    COL_NUM = 0
    COL_TITLE = 1
    COL_ARTIST = 2
    COL_ALBUM = 3
    COL_DURATION = 4

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._songs: list = []          # 全部歌曲数据（SongDict 列表）
        self._filtered: list = []       # 筛选后的歌曲数据
        self._current_song_id: Optional[int] = None  # 当前播放歌曲的 ID
        self._highlight_row: int = -1   # 当前高亮的行号

        self._init_ui()
        self._apply_style()

    # ======================== UI 搭建 ========================

    def _init_ui(self) -> None:
        """构建表格界面。"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 8, 4, 8)
        layout.setSpacing(4)

        # ---- 标题栏 ----
        self.title_label = QLabel("📋 歌曲列表", self)
        self.title_label.setFixedHeight(34)
        layout.addWidget(self.title_label)

        # ---- 歌曲表格 ----
        self.table = QTableWidget(self)
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["#", "歌名", "歌手", "专辑", "时长"])

        # 表格行为设置
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)   # 整行选中
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)  # 单选
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)    # 禁止编辑
        self.table.setShowGrid(False)                                    # 隐藏网格线
        self.table.verticalHeader().setVisible(False)                    # 隐藏行号

        # 列宽设置
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(self.COL_NUM, QHeaderView.Fixed)
        header.setSectionResizeMode(self.COL_TITLE, QHeaderView.Stretch)
        header.setSectionResizeMode(self.COL_ARTIST, QHeaderView.Stretch)
        header.setSectionResizeMode(self.COL_ALBUM, QHeaderView.Stretch)
        header.setSectionResizeMode(self.COL_DURATION, QHeaderView.Fixed)
        self.table.setColumnWidth(self.COL_NUM, 60)
        self.table.setColumnWidth(self.COL_DURATION, 85)

        # 连接点击事件
        self.table.cellClicked.connect(self._on_cell_clicked)

        layout.addWidget(self.table, stretch=1)

        # ---- 底部状态标签 ----
        self.count_label = QLabel("共 0 首歌曲", self)
        self.count_label.setFixedHeight(26)
        layout.addWidget(self.count_label)

    def _apply_style(self) -> None:
        """应用粉白风格样式。"""
        self.setStyleSheet(f"""
            SongListWidget {{
                background-color: {COLORS.BG_MEDIUM};
            }}
            QLabel {{
                color: {COLORS.TEXT_PRIMARY};
                {FONTS.get_font(15, bold=True)}
            }}
            QTableWidget {{
                background-color: {COLORS.BG_MEDIUM};
                color: {COLORS.TEXT_PRIMARY};
                border: 1px solid {COLORS.BG_LIGHT};
                gridline-color: {COLORS.BG_LIGHT};
                {FONTS.get_font(14)}
                alternate-background-color: {COLORS.BG_LIGHT};
            }}
            QTableWidget::item {{
                padding: 4px 8px;
                border-bottom: 1px solid {COLORS.BG_LIGHT};
            }}
            QTableWidget::item:hover {{
                background-color: {COLORS.PRIMARY_PINK_LIGHT};
            }}
            QTableWidget::item:selected {{
                background-color: {COLORS.PRIMARY_PINK};
                color: #FFFFFF;
            }}
            QHeaderView::section {{
                background-color: {COLORS.BG_DARK};
                color: {COLORS.TEXT_PRIMARY};
                padding: 6px 8px;
                border: none;
                border-bottom: 2px solid {COLORS.PRIMARY_PINK};
                {FONTS.get_font(15, bold=True)}
            }}
            QScrollBar:vertical {{
                background: {COLORS.BG_DARK};
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background: {COLORS.PRIMARY_PINK_LIGHT};
                border-radius: 4px;
                min-height: 40px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {COLORS.PRIMARY_PINK};
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

    # ======================== 事件处理 ========================

    def _on_cell_clicked(self, row: int, col: int) -> None:
        """
        用户点击表格某行时触发。
        获取该行对应的 song_dict 并发射 song_clicked 信号。
        """
        if row < 0 or row >= len(self._filtered):
            return

        song = self._filtered[row]
        if song:
            self.song_clicked.emit(song)

    # ======================== 公开方法（供 main.py 调用） ========================

    def load_songs(self, songs: list) -> None:
        """
        加载歌曲列表数据。

        Args:
            songs: SongDict 列表
        """
        self._songs = songs
        self._filtered = list(songs)
        self._refresh_table()

    def highlight_current_song(self, song: dict) -> None:
        """
        高亮当前正在播放的歌曲行。

        Args:
            song: 当前播放的 SongDict
        """
        song_id = song.get("id")
        self._current_song_id = song_id

        # 取消所有旧高亮
        self.clear_highlight()

        # 在筛选后的列表中查找对应行
        for row, s in enumerate(self._filtered):
            if s.get("id") == song_id:
                self._highlight_row = row
                # 设置该行背景色为粉色高亮
                for col in range(self.table.columnCount()):
                    item = self.table.item(row, col)
                    if item:
                        item.setBackground(QColor(COLORS.PRIMARY_PINK_LIGHT))
                        item.setForeground(QColor(COLORS.TEXT_PRIMARY))
                self.table.scrollToItem(
                    self.table.item(row, 0),
                    QAbstractItemView.PositionAtCenter,
                )
                break

    def clear_highlight(self) -> None:
        """取消所有行的高亮。"""
        if self._highlight_row >= 0:
            for col in range(self.table.columnCount()):
                item = self.table.item(self._highlight_row, col)
                if item:
                    # 恢复到默认背景
                    bg = QColor(COLORS.BG_MEDIUM)
                    item.setBackground(bg)
                    item.setForeground(QColor(COLORS.TEXT_PRIMARY))
        self._highlight_row = -1

    def filter_songs(self, keyword: str) -> None:
        """
        按歌名/歌手筛选歌曲列表。

        Args:
            keyword: 搜索关键词。空字符串恢复全部显示。
        """
        kw = keyword.strip().lower()
        if not kw:
            self._filtered = list(self._songs)
        else:
            self._filtered = [
                s for s in self._songs
                if kw in s.get("title", "").lower()
                or kw in s.get("artist", "").lower()
            ]
        self._refresh_table()

    # ======================== 内部方法 ========================

    def _refresh_table(self) -> None:
        """根据 _filtered 数据重新绘制表格。"""
        self.table.setRowCount(0)
        self.table.setRowCount(len(self._filtered))

        for row, song in enumerate(self._filtered):
            # 序号
            num_item = QTableWidgetItem(str(row + 1))
            num_item.setTextAlignment(Qt.AlignCenter)
            num_item.setData(Qt.UserRole, song)
            self.table.setItem(row, self.COL_NUM, num_item)

            # 歌名
            title_item = QTableWidgetItem(song.get("title", "未知"))
            self.table.setItem(row, self.COL_TITLE, title_item)

            # 歌手
            artist_item = QTableWidgetItem(song.get("artist", "未知"))
            self.table.setItem(row, self.COL_ARTIST, artist_item)

            # 专辑
            album_item = QTableWidgetItem(song.get("album", "未知"))
            self.table.setItem(row, self.COL_ALBUM, album_item)

            # 时长
            dur = song.get("duration", 0)
            m, s = divmod(dur, 60) if dur > 0 else (0, 0)
            dur_text = f"{m:02d}:{s:02d}" if dur > 0 else "--:--"
            dur_item = QTableWidgetItem(dur_text)
            dur_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, self.COL_DURATION, dur_item)

            # 行高
            self.table.setRowHeight(row, 42)

        self.count_label.setText(f"共 {len(self._filtered)} 首歌曲")

        # 如果之前有高亮行，重新应用
        if self._current_song_id is not None:
            for row, s in enumerate(self._filtered):
                if s.get("id") == self._current_song_id:
                    # 临时设置高亮（会在外部调用 highlight_current_song 时正式应用）
                    break


# ============================================================================
#  独立运行测试
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    from PyQt5.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    palette.setColor(QPalette.Base, QColor(COLORS.BG_MEDIUM))
    palette.setColor(QPalette.Text, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = SongListWidget()
    w.setMinimumWidth(500)
    w.setWindowTitle("3号 — 中间歌曲列表（独立测试）")

    # 加载测试数据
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
        print(f"[测试] 点击了歌曲: {song.get('title')} — {song.get('artist')}")
        w.highlight_current_song(song)

    w.song_clicked.connect(on_song_clicked)
    w.show()
    sys.exit(app.exec_())
