"""
===============================================================================
  异常弹窗 & 界面美化工具  error_dialog.py  —  樱韵乐盒音乐播放器
  ===============================================================================
  职责：
    1. 自定义错误/信息/确认弹窗（替代原生 QMessageBox），粉白风格统一。
    2. 全局异常捕获钩子（sys.excepthook 重写）。
    3. QSS 样式辅助工具函数（按钮/面板/输入框统一模板）。

  公开函数：
    show_error_dialog(parent, title, message)       → 错误弹窗（红色 ❌ 图标）
    show_info_dialog(parent, title, message)        → 信息弹窗（蓝色 ℹ 图标）
    show_confirm_dialog(parent, title, message)     → 确认弹窗（⚠ 图标，含确定/取消双按钮）
    install_global_exception_hook(app)              → 安装全局异常捕获钩子
    get_button_style(width, height)                 → 获取粉色按钮 QSS 模板
    get_panel_style()                               → 获取标准面板 QSS 模板
    get_input_style()                               → 获取标准输入框 QSS 模板

  弹窗特性：
    - 无边框 + 圆角（FramelessWindowHint + border-radius 12px）
    - 玫红边框 + 粉色主题按钮
    - ESC 键关闭
    - 自动居中于父窗口

  作者：6号 — 秦文娟
===============================================================================
"""

# ---------- 标准库 ----------
import sys                        # sys.excepthook 全局异常钩子、sys.exit()
import traceback                  # 格式化异常堆栈跟踪
from typing import Optional       # 类型提示

# ---------- PyQt5 GUI 控件 ----------
from PyQt5.QtWidgets import (
    QDialog,           # 对话框基类
    QVBoxLayout,       # 垂直布局
    QHBoxLayout,       # 水平布局
    QLabel,            # 文本标签（标题、消息内容、图标）
    QPushButton,       # 按钮（确定、取消）
    QApplication,      # Qt 应用实例
    QWidget,           # 基础父类
    QMessageBox,       # 原生消息框（导入备用）
)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint
# Qt: 对齐/窗口标志 ｜ QPropertyAnimation: 控件动画 ｜ QEasingCurve: 缓动曲线
from PyQt5.QtGui import QPalette, QColor, QFont, QIcon  # 调色板/颜色/字体/图标

# ---------- 项目内模块 ----------
from config import COLORS, FONTS  # 全局配色和字体


# ============================================================================
#  自定义弹窗基类（_StyledDialog）
# ============================================================================
class _StyledDialog(QDialog):
    """
    自定义粉白风格弹窗基类。

    继承 QDialog，提供：
      - 深色（粉白）背景，玫红边框 + 12px 圆角
      - 粉色主题的"确定"按钮
      - ESC 键关闭
      - 无边框窗口（FramelessWindowHint）
      - 自动居中于父窗口
    """

    def __init__(self, parent: Optional[QWidget], title: str, message: str,
                 icon_text: str = "ℹ"):
        """
        初始化弹窗。

        Args:
            parent: 父窗口（None 则居中于屏幕）
            title: 弹窗标题（显示在顶部标题栏）
            message: 弹窗正文内容（支持多行）
            icon_text: 图标 emoji（❌ 错误 / ℹ 信息 / ⚠ 确认）
        """
        super().__init__(parent)

        # 窗口标志：无边框对话框
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setFixedSize(480, 240)  # 固定尺寸（不随内容变化）
        self.setModal(True)          # 模态对话框（阻塞父窗口交互）

        self._init_ui(message, icon_text)  # 搭建界面
        self._apply_style()                # 应用 QSS 样式

        # 自动居中于父窗口
        if parent:
            parent_center = parent.frameGeometry().center()   # 父窗口中心点
            frame_center = self.frameGeometry()               # 本窗口的几何信息
            frame_center.moveCenter(parent_center)             # 移动中心点到父窗口中心
            self.move(frame_center.topLeft())                 # 应用新位置

    def _init_ui(self, message: str, icon_text: str) -> None:
        """构建弹窗界面：图标 + 标题 + 关闭按钮 + 消息内容 + 确定按钮。"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)  # 内边距
        layout.setSpacing(16)                      # 各部分间距

        # ---- 第一行：图标 + 标题 + 关闭按钮 ----
        header = QHBoxLayout()

        # 大号图标（左侧）
        icon_label = QLabel(icon_text, self)
        icon_label.setStyleSheet(f"font-size: 40px; border: none;")
        header.addWidget(icon_label)

        # 标题文字（粉色粗体）
        title_label = QLabel(self.windowTitle(), self)  # windowTitle 在 __init__ 中已设置
        title_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(18, bold=True)}; border: none;"
        )
        header.addWidget(title_label)
        header.addStretch()  # 把关闭按钮推到最右侧

        # 关闭按钮（✕）
        close_btn = QPushButton("✕", self)
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.reject)  # reject() → 关闭弹窗并返回 QDialog.Rejected
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {COLORS.TEXT_SECONDARY};
                border: none; font-size: 16px;
            }}
            QPushButton:hover {{ color: {COLORS.TEXT_PRIMARY}; }}
        """)
        header.addWidget(close_btn)
        layout.addLayout(header)

        # ---- 消息正文（自动换行）----
        msg_label = QLabel(message, self)
        msg_label.setWordWrap(True)  # 文字过长时自动换行
        msg_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(15)}; border: none;"
        )
        layout.addWidget(msg_label, stretch=1)  # stretch=1 占满中间空间

        # ---- 底部按钮（靠右）----
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()  # 推按钮到右侧

        self.ok_btn = QPushButton("确定", self)
        self.ok_btn.setFixedSize(100, 40)
        self.ok_btn.setCursor(Qt.PointingHandCursor)
        self.ok_btn.clicked.connect(self.accept)  # accept() → 关闭弹窗并返回 QDialog.Accepted
        btn_layout.addWidget(self.ok_btn)

        layout.addLayout(btn_layout)

    def _apply_style(self) -> None:
        """应用粉白弹窗 QSS 样式。"""
        self.setStyleSheet(f"""
            _StyledDialog {{
                background-color: {COLORS.BG_MEDIUM};             /* 纯白背景 */
                border: 2px solid {COLORS.PRIMARY_PINK};          /* 玫红边框 */
                border-radius: 12px;                              /* 圆角 */
            }}
        """)
        # 确定按钮：粉色圆角
        self.ok_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS.PRIMARY_PINK};          /* 玫红底色 */
                color: white;
                border: none;
                border-radius: 6px;
                {FONTS.get_font(14, bold=True)}
            }}
            QPushButton:hover {{
                background-color: {COLORS.PRIMARY_PINK_DARK};    /* 悬停深玫红 */
            }}
            QPushButton:pressed {{
                background-color: #C0406A;                        /* 按下更深 */
            }}
        """)

    def keyPressEvent(self, event) -> None:
        """ESC 键关闭弹窗（等价于点击 ✕）。"""
        if event.key() == Qt.Key_Escape:
            self.reject()
        super().keyPressEvent(event)


# ============================================================================
#  确认弹窗（_ConfirmDialog，继承自 _StyledDialog）
# ============================================================================
class _ConfirmDialog(_StyledDialog):
    """
    带"确定"和"取消"两个按钮的确认弹窗。
    继承 _StyledDialog，仅重写按钮区域布局。
    """

    def __init__(self, parent, title: str, message: str):
        """初始化确认弹窗（⚠ 图标）。"""
        super().__init__(parent, title, message, icon_text="⚠")

    def _init_ui(self, message: str, icon_text: str) -> None:
        """重写界面搭建：双按钮（取消 + 确定）。"""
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
        layout.addLayout(header)

        # ---- 消息正文 ----
        msg_label = QLabel(message, self)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet(
            f"color: {COLORS.TEXT_PRIMARY}; {FONTS.get_font(15)}; border: none;"
        )
        layout.addWidget(msg_label, stretch=1)

        # ---- 双按钮：取消（灰） + 确定（粉）----
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        # 取消按钮：淡粉边框 + 透明底
        self.cancel_btn = QPushButton("取消", self)
        self.cancel_btn.setFixedSize(100, 40)
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)  # 取消 → reject
        self.cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS.BG_LIGHT};              /* 淡粉底色 */
                color: {COLORS.TEXT_PRIMARY};
                border: 1px solid {COLORS.PRIMARY_PINK_LIGHT};   /* 淡粉边框 */
                border-radius: 6px;
                {FONTS.get_font(14, bold=True)}
            }}
            QPushButton:hover {{ background-color: {COLORS.PRIMARY_PINK_LIGHT}; }}  /* 悬停更粉 */
        """)
        btn_layout.addWidget(self.cancel_btn)

        # 确定按钮：粉色圆角
        self.ok_btn = QPushButton("确定", self)
        self.ok_btn.setFixedSize(100, 40)
        self.ok_btn.setCursor(Qt.PointingHandCursor)
        self.ok_btn.clicked.connect(self.accept)  # 确定 → accept
        btn_layout.addWidget(self.ok_btn)

        layout.addLayout(btn_layout)


# ============================================================================
#  公开弹窗函数
# ============================================================================

def show_error_dialog(parent: Optional[QWidget], title: str, message: str) -> None:
    """
    显示错误弹窗（红色 ❌ 图标）。

    Args:
        parent: 父窗口（None 则居中于屏幕）
        title: 弹窗标题（如 "文件错误"）
        message: 弹窗内容（如 "音频文件不存在: E:/music/xxx.mp3"）
    """
    dialog = _StyledDialog(parent, title, message, icon_text="❌")
    dialog.exec_()  # 模态执行（阻塞直到用户关闭）


def show_info_dialog(parent: Optional[QWidget], title: str, message: str) -> None:
    """
    显示信息提示弹窗（蓝色 ℹ 图标）。

    Args:
        parent: 父窗口
        title: 标题（如 "播放提示"）
        message: 内容
    """
    dialog = _StyledDialog(parent, title, message, icon_text="ℹ")
    dialog.exec_()


def show_confirm_dialog(parent: Optional[QWidget], title: str, message: str) -> bool:
    """
    显示确认弹窗（⚠ 图标，含确定/取消双按钮）。

    Args:
        parent: 父窗口
        title: 标题（如 "删除确认"）
        message: 内容（如 "确定要删除歌曲 xxx 吗？"）

    Returns:
        bool: True=用户点击确定, False=用户点击取消或关闭
    """
    dialog = _ConfirmDialog(parent, title, message)
    result = dialog.exec_()               # 模态执行
    return result == QDialog.Accepted     # 比较返回值判断是否确认


# ============================================================================
#  全局异常捕获钩子
# ============================================================================

def install_global_exception_hook(app: QApplication) -> None:
    """
    安装全局异常捕获钩子，替换 sys.excepthook。

    效果：程序任意位置发生未捕获异常时，自动弹出美化错误弹窗，
    同时将堆栈打印到控制台，最后调用原始 hook。

    Args:
        app: QApplication 实例（当前未直接使用，保留作为扩展点）

    使用方式（在 main.py 中调用一次）：
        install_global_exception_hook(app)
    """
    original_hook = sys.excepthook  # 保存原始钩子

    def global_excepthook(exc_type, exc_value, exc_tb):
        """全局异常处理函数：打印堆栈 + 弹出错误对话框。"""
        # 打印到控制台（调试用）
        traceback.print_exception(exc_type, exc_value, exc_tb)

        # 构造用户友好的错误消息
        error_msg = f"{exc_type.__name__}: {exc_value}"          # 如 "FileNotFoundError: ..."
        detail = "".join(traceback.format_tb(exc_tb, limit=3))   # 只取最近 3 层堆栈
        show_error_dialog(None, "程序异常",
                          f"{error_msg}\n\n详细信息:\n{detail}")

        # 调用原始钩子（保持标准错误处理行为）
        original_hook(exc_type, exc_value, exc_tb)

    sys.excepthook = global_excepthook  # 替换全局异常钩子


# ============================================================================
#  QSS 样式辅助工具函数
# ============================================================================

def get_button_style(width: int = 100, height: int = 40) -> str:
    """
    获取统一的粉红按钮 QSS 模板。供全组在其他模块复用。

    用法：
        btn.setStyleSheet(get_button_style(120, 40))

    Args:
        width: 按钮最小宽度（px），默认 100
        height: 按钮最小高度（px），默认 40

    Returns:
        str: QSS 样式字符串（含 hover/pressed/disabled 状态）
    """
    return f"""
        QPushButton {{
            background-color: {COLORS.PRIMARY_PINK};          /* 玫红底色 */
            color: white;
            border: none;
            border-radius: 6px;
            min-width: {width}px;
            min-height: {height}px;
            {FONTS.get_font(14, bold=True)}
        }}
        QPushButton:hover {{
            background-color: {COLORS.PRIMARY_PINK_DARK};    /* 悬停深玫红 */
        }}
        QPushButton:pressed {{
            background-color: #C0406A;                        /* 按下更深 */
        }}
        QPushButton:disabled {{
            background-color: {COLORS.BG_LIGHT};              /* 禁用时灰色 */
            color: {COLORS.TEXT_SECONDARY};
        }}
    """


def get_panel_style() -> str:
    """
    获取标准面板 QSS 模板（纯白背景 + 淡粉边框 + 8px 圆角）。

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
    获取标准输入框 QSS 模板（浅粉底 + 玫红 focus 高亮边框）。

    Returns:
        str: QSS 样式字符串
    """
    return f"""
        QLineEdit {{
            background-color: {COLORS.BG_DARK};              /* 浅粉底 */
            color: {COLORS.TEXT_PRIMARY};                     /* 深紫褐文字 */
            border: 1px solid {COLORS.BG_LIGHT};
            border-radius: 4px;
            padding: 6px 12px;
            {FONTS.get_font(14)}
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS.PRIMARY_PINK};         /* focus 时玫红边框 */
        }}
    """


# ============================================================================
#  独立运行测试（python error_dialog.py 即可运行）
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # 粉白主题调色板
    from PyQt5.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    # 安装全局异常捕获钩子
    install_global_exception_hook(app)

    # 依次测试三种弹窗
    print("[测试] 显示错误弹窗...")
    show_error_dialog(None, "文件错误",
                       "音频文件不存在:\nE:/music/晴天.mp3\n\n请检查文件路径是否正确。")

    print("[测试] 显示信息弹窗...")
    show_info_dialog(None, "播放提示", "已成功添加到播放列表！")

    print("[测试] 显示确认弹窗...")
    result = show_confirm_dialog(None, "删除确认",
                                 "确定要删除歌曲「晴天.mp3」吗？\n此操作不可撤销。")
    print(f"[测试] 用户选择: {'确定' if result else '取消'}")

    # 测试 QSS 工具函数
    print(f"\n[测试] 按钮样式模板:\n{get_button_style(100, 36)}")

    sys.exit(0)
