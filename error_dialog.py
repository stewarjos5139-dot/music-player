"""
===============================================================================
  异常弹窗 & 附加美化  error_dialog.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 自定义错误弹窗（替代原生 QMessageBox），深色风格统一。
    2. 自定义信息提示弹窗。
    3. 全局异常捕获钩子。
    4. 全局界面美化辅助工具（按钮样式、背景样式等 QSS 生成器）。

  公开函数：
    show_error_dialog(parent, title, message)    → 错误弹窗
    show_info_dialog(parent, title, message)     → 信息弹窗
    show_confirm_dialog(parent, title, message)  → 确认弹窗，返回 bool
    install_global_exception_hook(app)           → 安装全局异常捕获
    get_button_style(width, height)              → 获取按钮 QSS 模板
    get_panel_style()                            → 获取面板 QSS 模板

  作者：5号 — 秦文娟
===============================================================================
"""

import sys
import traceback
from typing import Optional

from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QApplication,
    QWidget,
    QMessageBox,
)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint
from PyQt5.QtGui import QPalette, QColor, QFont, QIcon

from config import COLORS, FONTS


# ============================================================================
#  自定义弹窗基类
# ============================================================================
class _StyledDialog(QDialog):
    """
    自定义深色风格弹窗基类。

    特点：
      - 深色背景，圆角边框
      - 绿色主题按钮
      - 支持 ESC 关闭
      - 居中显示在父窗口上
    """

    def __init__(self, parent: Optional[QWidget], title: str, message: str,
                 icon_text: str = "ℹ"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setFixedSize(480, 240)
        self.setModal(True)

        self._init_ui(message, icon_text)
        self._apply_style()

        # 居中于父窗口
        if parent:
            parent_center = parent.frameGeometry().center()
            frame_center = self.frameGeometry()
            frame_center.moveCenter(parent_center)
            self.move(frame_center.topLeft())

    def _init_ui(self, message: str, icon_text: str) -> None:
        """构建弹窗界面。"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # ---- 图标 + 标题 ----
        header = QHBoxLayout()
        icon_label = QLabel(icon_text, self)
        icon_label.setStyleSheet(f"font-size: 40px; border: none;")
        header.addWidget(icon_label)

        title_label = QLabel(self.windowTitle(), self)
        title_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(18, bold=True)}; border: none;"
        )
        header.addWidget(title_label)
        header.addStretch()

        # 关闭按钮
        close_btn = QPushButton("✕", self)
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.reject)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {COLORS.TEXT_SECONDARY};
                border: none; font-size: 16px;
            }}
            QPushButton:hover {{ color: {COLORS.TEXT_PRIMARY}; }}
        """)
        header.addWidget(close_btn)
        layout.addLayout(header)

        # ---- 消息内容 ----
        msg_label = QLabel(message, self)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(15)}; border: none;"
        )
        layout.addWidget(msg_label, stretch=1)

        # ---- 按钮 ----
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.ok_btn = QPushButton("确定", self)
        self.ok_btn.setFixedSize(100, 40)
        self.ok_btn.setCursor(Qt.PointingHandCursor)
        self.ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.ok_btn)

        layout.addLayout(btn_layout)

    def _apply_style(self) -> None:
        """应用粉白风格弹窗样式。"""
        self.setStyleSheet(f"""
            _StyledDialog {{
                background-color: {COLORS.BG_MEDIUM};
                border: 2px solid {COLORS.PRIMARY_PINK};
                border-radius: 12px;
            }}
        """)
        self.ok_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS.PRIMARY_PINK};
                color: white;
                border: none;
                border-radius: 6px;
                {FONTS.get_font(14, bold=True)}
            }}
            QPushButton:hover {{
                background-color: {COLORS.PRIMARY_PINK_DARK};
            }}
            QPushButton:pressed {{
                background-color: #C0406A;
            }}
        """)

    def keyPressEvent(self, event) -> None:
        """ESC 键关闭。"""
        if event.key() == Qt.Key_Escape:
            self.reject()
        super().keyPressEvent(event)


class _ConfirmDialog(_StyledDialog):
    """带确认/取消两个按钮的确认弹窗。"""

    def __init__(self, parent, title: str, message: str):
        super().__init__(parent, title, message, icon_text="⚠")

    def _init_ui(self, message: str, icon_text: str) -> None:
        """重写按钮区域，增加取消按钮。"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # 图标 + 标题
        header = QHBoxLayout()
        icon_label = QLabel(icon_text, self)
        icon_label.setStyleSheet(f"font-size: 40px; border: none;")
        header.addWidget(icon_label)
        title_label = QLabel(self.windowTitle(), self)
        title_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(18, bold=True)}; border: none;"
        )
        header.addWidget(title_label)
        header.addStretch()
        layout.addLayout(header)

        # 消息
        msg_label = QLabel(message, self)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(15)}; border: none;"
        )
        layout.addWidget(msg_label, stretch=1)

        # 双按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.cancel_btn = QPushButton("取消", self)
        self.cancel_btn.setFixedSize(100, 40)
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)
        self.cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS.BG_LIGHT};
                color: {COLORS.TEXT_PRIMARY};
                border: 1px solid {COLORS.PRIMARY_PINK_LIGHT};
                border-radius: 6px;
                {FONTS.get_font(14, bold=True)}
            }}
            QPushButton:hover {{ background-color: {COLORS.PRIMARY_PINK_LIGHT}; }}
        """)
        btn_layout.addWidget(self.cancel_btn)

        self.ok_btn = QPushButton("确定", self)
        self.ok_btn.setFixedSize(100, 40)
        self.ok_btn.setCursor(Qt.PointingHandCursor)
        self.ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.ok_btn)

        layout.addLayout(btn_layout)


# ============================================================================
#  公开弹窗函数
# ============================================================================

def show_error_dialog(parent: Optional[QWidget], title: str, message: str) -> None:
    """
    显示错误弹窗。

    Args:
        parent: 父窗口
        title: 标题（如 "文件错误"）
        message: 内容（如 "音频文件不存在"）
    """
    dialog = _StyledDialog(parent, title, message, icon_text="❌")
    dialog.exec_()


def show_info_dialog(parent: Optional[QWidget], title: str, message: str) -> None:
    """
    显示信息提示弹窗。

    Args:
        parent: 父窗口
        title: 标题
        message: 内容
    """
    dialog = _StyledDialog(parent, title, message, icon_text="ℹ")
    dialog.exec_()


def show_confirm_dialog(parent: Optional[QWidget], title: str, message: str) -> bool:
    """
    显示确认弹窗（带确定/取消）。

    Args:
        parent: 父窗口
        title: 标题
        message: 内容

    Returns:
        bool: True=用户点击确定, False=取消
    """
    dialog = _ConfirmDialog(parent, title, message)
    result = dialog.exec_()
    return result == QDialog.Accepted


# ============================================================================
#  全局异常捕获钩子
# ============================================================================

def install_global_exception_hook(app: QApplication) -> None:
    """
    安装全局异常捕获钩子。
    程序任意位置发生未捕获异常时，自动弹出错误弹窗。

    使用方式（在 main.py 中调用）：
        install_global_exception_hook(app)

    Args:
        app: QApplication 实例
    """
    original_hook = sys.excepthook

    def global_excepthook(exc_type, exc_value, exc_tb):
        """全局异常处理函数。"""
        # 打印到控制台（调试用）
        traceback.print_exception(exc_type, exc_value, exc_tb)

        # 弹出错误对话框
        error_msg = f"{exc_type.__name__}: {exc_value}"
        detail = "".join(traceback.format_tb(exc_tb, limit=3))
        show_error_dialog(None, "程序异常",
                          f"{error_msg}\n\n详细信息:\n{detail}")

        # 调用原始 hook
        original_hook(exc_type, exc_value, exc_tb)

    sys.excepthook = global_excepthook
    print("[error_dialog] 全局异常捕获已安装。")


# ============================================================================
#  QSS 样式辅助工具（供全组使用）
# ============================================================================

def get_button_style(width: int = 90, height: int = 34) -> str:
    """
    获取统一的绿色按钮 QSS 模板。

    用法：
        btn.setStyleSheet(get_button_style(120, 40))

    Args:
        width: 按钮宽度
        height: 按钮高度

    Returns:
        str: QSS 样式字符串
    """
    return f"""
        QPushButton {{
            background-color: {COLORS.PRIMARY_GREEN};
            color: white;
            border: none;
            border-radius: 6px;
            min-width: {width}px;
            min-height: {height}px;
            {FONTS.get_font(12, bold=True)}
        }}
        QPushButton:hover {{
            background-color: {COLORS.PRIMARY_GREEN_DARK};
        }}
        QPushButton:pressed {{
            background-color: #C0406A;
        }}
        QPushButton:disabled {{
            background-color: {COLORS.BG_LIGHT};
            color: {COLORS.TEXT_SECONDARY};
        }}
    """


def get_panel_style() -> str:
    """
    获取标准面板 QSS 模板。

    Returns:
        str: QSS 样式字符串
    """
    return f"""
        background-color: {COLORS.BG_MEDIUM};
        border: 1px solid {COLORS.BG_LIGHT};
        border-radius: 8px;
    """


def get_input_style() -> str:
    """
    获取标准输入框 QSS 模板。

    Returns:
        str: QSS 样式字符串
    """
    return f"""
        QLineEdit {{
            background-color: {COLORS.BG_DARK};
            color: {COLORS.TEXT_PRIMARY};
            border: 1px solid {COLORS.BG_LIGHT};
            border-radius: 4px;
            padding: 6px 12px;
            {FONTS.get_font(14)}
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS.PRIMARY_PINK};
        }}
    """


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

    # 安装全局异常捕获
    install_global_exception_hook(app)

    # 测试三种弹窗
    print("[测试] 显示错误弹窗...")
    show_error_dialog(None, "文件错误", "音频文件不存在:\nE:/music/晴天.mp3\n\n请检查文件路径是否正确。")

    print("[测试] 显示信息弹窗...")
    show_info_dialog(None, "播放提示", "已成功添加到播放列表！")

    print("[测试] 显示确认弹窗...")
    result = show_confirm_dialog(None, "删除确认", "确定要删除歌曲「晴天.mp3」吗？\n此操作不可撤销。")
    print(f"[测试] 用户选择: {'确定' if result else '取消'}")

    # 测试 QSS 工具
    print(f"\n[测试] 按钮样式模板:\n{get_button_style(100, 36)}")

    sys.exit(0)
