"""
===============================================================================
  顶部搜索框组件  search_bar.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 提供搜索输入框和搜索按钮。
    2. 用户输入关键词后按回车或点击搜索按钮，发射 search_requested(str) 信号。
    3. 支持清空搜索功能。

  信号约定：
    search_requested = pyqtSignal(str)
      参数：搜索关键词字符串。空字符串表示清空搜索。

  作者：5号 — 秦文娟
===============================================================================
"""

import sys
from typing import Optional

from PyQt5.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QLabel,
    QApplication,
)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QPalette, QColor

from config import COLORS, FONTS


class SearchBarWidget(QWidget):
    """
    顶部搜索框组件。

    布局：
      ┌──────────────────────────────────────────────────────┐
      │  🔍  [________________搜索框________________] [搜索]  │
      └──────────────────────────────────────────────────────┘
    """

    # ⚠️ 核心信号：用户触发搜索时发射
    search_requested = pyqtSignal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._init_ui()
        self._apply_style()

    def _init_ui(self) -> None:
        """构建搜索栏界面。"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(8)

        # ---- 左侧 Logo / 标题 ----
        self.logo_label = QLabel("🎵 樱韵音乐盒", self)
        layout.addWidget(self.logo_label)

        layout.addStretch(1)

        # ---- 搜索图标 ----
        search_icon = QLabel("🔍", self)
        layout.addWidget(search_icon)

        # ---- 搜索输入框 ----
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("搜索歌名、歌手...")
        self.search_input.setFixedWidth(340)
        self.search_input.setFixedHeight(38)
        self.search_input.returnPressed.connect(self._on_search)
        # 实时搜索：输入时即筛选（0.3s 防抖可用 QTimer 实现，此处先做即时搜索）
        self.search_input.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.search_input)

        # ---- 搜索按钮 ----
        self.search_btn = QPushButton("搜索", self)
        self.search_btn.setFixedSize(72, 38)
        self.search_btn.setCursor(Qt.PointingHandCursor)
        self.search_btn.clicked.connect(self._on_search)
        layout.addWidget(self.search_btn)

        # ---- 清空按钮 ----
        self.clear_btn = QPushButton("✕", self)
        self.clear_btn.setFixedSize(36, 36)
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setToolTip("清空搜索")
        self.clear_btn.clicked.connect(self._on_clear)
        self.clear_btn.setVisible(False)  # 默认隐藏
        layout.addWidget(self.clear_btn)

        layout.addStretch(1)

        # ---- 右侧功能区 ----
        self.info_label = QLabel("", self)
        layout.addWidget(self.info_label)

    def _apply_style(self) -> None:
        """应用酷我风格样式。"""
        self.setStyleSheet(f"""
            SearchBarWidget {{
                background-color: {COLORS.BG_MEDIUM};
                border-bottom: 2px solid {COLORS.BG_LIGHT};
            }}
        """)

        self.logo_label.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(22, bold=True)}; border: none;"
        )

        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS.BG_DARK};
                color: {COLORS.TEXT_PRIMARY};
                border: 1px solid {COLORS.PRIMARY_PINK_LIGHT};
                border-radius: 19px;
                padding: 4px 20px;
                {FONTS.get_font(14)}
            }}
            QLineEdit:focus {{
                border: 2px solid {COLORS.PRIMARY_PINK};
            }}
        """)

        self.search_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS.PRIMARY_PINK};
                color: white;
                border: none;
                border-radius: 19px;
                {FONTS.get_font(14, bold=True)}
            }}
            QPushButton:hover {{
                background-color: {COLORS.PRIMARY_PINK_DARK};
            }}
            QPushButton:pressed {{
                background-color: #C0406A;
            }}
        """)

        self.clear_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {COLORS.TEXT_SECONDARY};
                border: none;
                border-radius: 18px;
                {FONTS.get_font(16)}
            }}
            QPushButton:hover {{
                background-color: {COLORS.BG_LIGHT};
                color: {COLORS.PRIMARY_PINK};
            }}
        """)

        self.info_label.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; {FONTS.get_font(14)}; border: none;"
        )

    # ========================  事件处理  ========================

    def _on_search(self) -> None:
        """搜索按钮点击或回车时触发。"""
        keyword = self.search_input.text().strip()
        self.search_requested.emit(keyword)
        self.clear_btn.setVisible(bool(keyword))

    def _on_text_changed(self, text: str) -> None:
        """输入框文字变化时实时搜索。"""
        keyword = text.strip()
        self.search_requested.emit(keyword)
        self.clear_btn.setVisible(bool(keyword))

    def _on_clear(self) -> None:
        """清空搜索。"""
        self.search_input.clear()
        self.search_requested.emit("")
        self.clear_btn.setVisible(False)

    # ========================  公开方法  ========================

    def set_info_text(self, text: str) -> None:
        """设置右侧信息文本（如显示当前歌曲数）。"""
        self.info_label.setText(text)

    def get_keyword(self) -> str:
        """获取当前搜索关键词。"""
        return self.search_input.text().strip()


# ============================================================================
#  独立运行测试
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    from PyQt5.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = SearchBarWidget()
    w.setWindowTitle("6号 — 搜索框组件（独立测试）")
    w.search_requested.connect(lambda kw: print(f"[测试] 搜索关键词: '{kw}'"))
    w.set_info_text("共 0 首")
    w.show()
    sys.exit(app.exec_())
