"""
===============================================================================
  顶部搜索框组件  search_bar.py  —  樱韵乐盒音乐播放器
  ===============================================================================
  职责：
    1. 提供搜索输入框（QLineEdit）和搜索按钮（QPushButton）。
    2. 用户输入关键词后按回车或点击搜索按钮，发射 search_requested(str) 信号。
    3. 支持实时搜索（输入即搜）和清空按钮。

  信号约定：
    search_requested = pyqtSignal(str)
      参数：搜索关键词字符串。空字符串表示清空搜索，恢复显示全部歌曲。

  作者：6号 — 秦文娟
===============================================================================
"""

# ---------- 标准库 ----------
import sys                        # sys.exit() for standalone test
from typing import Optional       # 类型提示

# ---------- PyQt5 GUI 控件 ----------
from PyQt5.QtWidgets import (
    QWidget,           # 基础窗口
    QHBoxLayout,       # 水平布局
    QLineEdit,         # 单行文本输入框（搜索关键词）
    QPushButton,       # 按钮（搜索、清空）
    QLabel,            # 文本标签（Logo、图标、信息统计）
    QApplication,      # Qt 应用实例
)
from PyQt5.QtCore import pyqtSignal, Qt  # pyqtSignal: 自定义信号；Qt: 对齐常量
from PyQt5.QtGui import QPalette, QColor  # 调色板/颜色

# ---------- 项目内模块 ----------
from config import COLORS, FONTS  # 全局配色和字体


class SearchBarWidget(QWidget):
    """
    顶部搜索框组件。

    布局：
      ┌──────────────────────────────────────────────────────┐
      │ 🎵 酷我音乐盒  │  🔍 [___搜索框___] [搜索] [✕]  │ 共N首│
      └──────────────────────────────────────────────────────┘

    功能：
      - 输入文字时实时筛选歌曲列表（textChanged 信号）
      - 按回车或点击"搜索"按钮 → 发射 search_requested
      - 点击 ✕ 按钮 → 清空搜索框
      - 右侧信息区显示当前歌曲总数
    """

    # ⚠️ 核心信号：用户触发搜索时发射，main.py 收到后调用 center_panel.filter_songs()
    search_requested = pyqtSignal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        """初始化搜索栏。"""
        super().__init__(parent)

        self._init_ui()       # 搭建布局
        self._apply_style()   # 应用粉白 QSS 样式

    def _init_ui(self) -> None:
        """构建搜索栏界面：Logo + 搜索框 + 按钮 + 信息区。"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)  # 内边距
        layout.setSpacing(8)                     # 水平间距

        # ---- 左侧 Logo / 标题 ----
        self.logo_label = QLabel("🎵 樱韵音乐盒", self)
        layout.addWidget(self.logo_label)

        layout.addStretch(1)  # 弹性空间（把搜索框推到中间）

        # ---- 搜索图标 ----
        search_icon = QLabel("🔍", self)
        layout.addWidget(search_icon)

        # ---- 搜索输入框（核心控件）----
        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("搜索歌名、歌手...")  # 占位提示文字
        self.search_input.setFixedWidth(340)                      # 固定宽度
        self.search_input.setFixedHeight(38)                      # 固定高度
        self.search_input.returnPressed.connect(self._on_search)  # 按回车 → 搜索
        # 实时搜索：输入文字时即时触发筛选，体验流畅
        self.search_input.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.search_input)

        # ---- 搜索按钮 ----
        self.search_btn = QPushButton("搜索", self)
        self.search_btn.setFixedSize(72, 38)
        self.search_btn.setCursor(Qt.PointingHandCursor)  # 鼠标变为手型
        self.search_btn.clicked.connect(self._on_search)
        layout.addWidget(self.search_btn)

        # ---- 清空按钮（默认隐藏，有搜索内容时显示）----
        self.clear_btn = QPushButton("✕", self)
        self.clear_btn.setFixedSize(36, 36)
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setToolTip("清空搜索")
        self.clear_btn.clicked.connect(self._on_clear)
        self.clear_btn.setVisible(False)  # 初始隐藏，有文字时才显示
        layout.addWidget(self.clear_btn)

        layout.addStretch(1)  # 弹性空间

        # ---- 右侧信息区（显示"共 N 首"）----
        self.info_label = QLabel("", self)
        layout.addWidget(self.info_label)

    def _apply_style(self) -> None:
        """应用粉白少女风 QSS 样式。"""
        # 搜索栏全局样式
        self.setStyleSheet(f"""
            SearchBarWidget {{
                background-color: {COLORS.BG_MEDIUM};        /* 纯白背景 */
                border-bottom: 2px solid {COLORS.BG_LIGHT};  /* 底边淡粉分隔线 */
            }}
        """)

        # Logo：粉色粗体大字
        self.logo_label.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(22, bold=True)}; border: none;"
        )

        # 搜索输入框样式（圆角、淡粉边框、focus 时玫红高亮）
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS.BG_DARK};             /* 浅粉底 */
                color: {COLORS.TEXT_PRIMARY};                   /* 深紫褐文字 */
                border: 1px solid {COLORS.PRIMARY_PINK_LIGHT};  /* 淡粉边框 */
                border-radius: 19px;                            /* 大圆角（胶囊形） */
                padding: 4px 20px;
                {FONTS.get_font(14)}
            }}
            QLineEdit:focus {{
                border: 2px solid {COLORS.PRIMARY_PINK};       /* 获得焦点时玫红加粗边框 */
            }}
        """)

        # 搜索按钮：玫红圆角
        self.search_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS.PRIMARY_PINK};       /* 玫红底色 */
                color: white;                                   /* 白色文字 */
                border: none;
                border-radius: 19px;                            /* 大圆角 */
                {FONTS.get_font(14, bold=True)}
            }}
            QPushButton:hover {{
                background-color: {COLORS.PRIMARY_PINK_DARK};  /* 悬停深玫红 */
            }}
            QPushButton:pressed {{
                background-color: #C0406A;                     /* 按下更深 */
            }}
        """)

        # 清空按钮：透明底 × 灰色
        self.clear_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {COLORS.TEXT_SECONDARY};
                border: none;
                border-radius: 18px;
                {FONTS.get_font(16)}
            }}
            QPushButton:hover {{
                background-color: {COLORS.BG_LIGHT};           /* 悬停淡粉 */
                color: {COLORS.PRIMARY_PINK};                  /* 悬停变玫红 */
            }}
        """)

        # 信息区：灰粉文字
        self.info_label.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; {FONTS.get_font(14)}; border: none;"
        )

    # ========================  事件处理  ========================

    def _on_search(self) -> None:
        """搜索按钮点击 / 回车键按下 → 发射 search_requested 信号。
        同时控制清空按钮的可见性。
        """
        keyword = self.search_input.text().strip()
        self.search_requested.emit(keyword)              # 发射关键词给 main.py
        self.clear_btn.setVisible(bool(keyword))         # 有关键词时显示清空按钮

    def _on_text_changed(self, text: str) -> None:
        """输入框文字变化 → 实时搜索。实现输入即搜的流畅体验。"""
        keyword = text.strip()
        self.search_requested.emit(keyword)              # 实时筛选
        self.clear_btn.setVisible(bool(keyword))         # 有关键词时显示清空按钮

    def _on_clear(self) -> None:
        """清空搜索框内容，恢复显示全部歌曲。"""
        self.search_input.clear()
        self.search_requested.emit("")                   # 空字符串 = 恢复全部
        self.clear_btn.setVisible(False)                 # 隐藏清空按钮

    # ========================  公开方法  ========================

    def set_info_text(self, text: str) -> None:
        """设置右侧信息文本（如"共 84 首"）。由 main.py 在加载列表时调用。"""
        self.info_label.setText(text)

    def get_keyword(self) -> str:
        """获取当前搜索关键词（去首尾空格）。供外部查询当前搜索状态。"""
        return self.search_input.text().strip()


# ============================================================================
#  独立运行测试（python search_bar.py 即可运行）
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # 粉白主题调色板
    from PyQt5.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = SearchBarWidget()
    w.setWindowTitle("搜索框 — 独立测试")
    w.search_requested.connect(lambda kw: print(f"[测试] 搜索关键词: '{kw}'"))
    w.set_info_text("共 0 首")
    w.show()
    sys.exit(app.exec_())
