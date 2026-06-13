"""
===============================================================================
  底部播放控制栏  control_bar.py  —  樱韵乐盒音乐播放器
  ===============================================================================
  职责：
    1. 底部常驻播放控制区：播放/暂停、上一首、下一首、进度条、音量、模式切换。
    2. 所有按钮发射信号，由 main.py 连接到播放器核心方法。
    3. 接收播放器信号，实时更新进度条、歌曲信息、播放状态图标。

  信号约定（UI → 外部，由 main.py 连接）：
    btn_play_pause_clicked  —— 播放/暂停按钮被点击
    btn_next_clicked        —— 下一首按钮被点击
    btn_prev_clicked        —— 上一首按钮被点击
    volume_changed(int)     —— 音量滑块值变化（0-100）
    progress_seek(int)      —— 进度条拖拽/点击的目标秒数
    mode_btn_clicked        —— 播放模式按钮被点击

  公开方法（外部 → UI，由 main.py 调用）：
    update_progress(int)      —— 更新进度条位置和时间标签
    update_now_playing(dict)  —— 更新歌曲信息（歌名、歌手、时长）
    toggle_play_icon(bool)    —— 切换播放/暂停按钮图标
    reset_ui()                —— 停止时重置所有控件
    update_mode_display(PLAY_MODE) —— 更新模式按钮图标

  作者：4号 — 秦梦晴
===============================================================================
"""

# ---------- 标准库 ----------
import sys                        # sys.exit() for standalone test
from typing import Optional       # 类型提示

# ---------- PyQt5 GUI 控件 ----------
from PyQt5.QtWidgets import (
    QWidget,           # 基础窗口部件
    QHBoxLayout,       # 水平布局
    QVBoxLayout,       # 垂直布局
    QPushButton,       # 按钮控件
    QSlider,           # 滑块控件（进度条、音量条）
    QLabel,            # 文本标签
    QApplication,      # Qt 应用实例
    QSizePolicy,       # 尺寸策略（控制拉伸行为）
)
from PyQt5.QtCore import pyqtSignal, Qt  # pyqtSignal: 自定义信号；Qt: 对齐/方向常量
from PyQt5.QtGui import QFont, QPalette, QColor  # 字体/调色板/颜色

# ---------- 项目内模块 ----------
from config import COLORS, FONTS, PLAY_MODE  # 全局配色、字体、播放模式枚举


class ControlBarWidget(QWidget):
    """
    底部播放控制栏。

    布局结构（水平双行）：
      ┌──────────────────────────────────────────────────────────────────┐
      │ 00:00 ────────────────●───────────────────── 03:45               │ ← 进度条行
      │ 🎵 歌名 - 歌手  │  🔁  ⏮  ⏯  ⏭  │  🔊 ━━━━━  │               │ ← 控制按钮行
      └──────────────────────────────────────────────────────────────────┘
    """

    # ========================  信号定义（UI → 外部） ========================

    btn_play_pause_clicked = pyqtSignal()  # 播放/暂停按钮点击
    btn_next_clicked = pyqtSignal()        # 下一首按钮点击
    btn_prev_clicked = pyqtSignal()        # 上一首按钮点击
    volume_changed = pyqtSignal(int)       # 音量滑块变化，参数=0~100
    progress_seek = pyqtSignal(int)        # 进度条拖拽跳转，参数=目标秒数
    mode_btn_clicked = pyqtSignal()        # 播放模式按钮点击

    # ========================  初始化  ========================

    def __init__(self, parent: Optional[QWidget] = None):
        """初始化控制栏：创建 UI + 应用样式 + 设置初始状态。"""
        super().__init__(parent)

        # 内部状态标志
        self._is_playing: bool = False             # 当前是否正在播放（控制播放按钮图标）
        self._is_seeking: bool = False             # 用户是否正在拖拽进度条（拖拽时不覆盖滑块位置）
        self._duration: int = 0                    # 当前歌曲总时长（秒），0 表示未知
        self._current_mode: PLAY_MODE = PLAY_MODE.SEQUENTIAL  # 当前播放模式（默认顺序）

        self._init_ui()       # 搭建布局
        self._apply_style()   # 应用粉色 QSS 样式

    # ========================  UI 搭建  ========================

    def _init_ui(self) -> None:
        """构建控制栏界面：进度条行 + 控制按钮行。"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 4, 8, 4)   # 内边距
        main_layout.setSpacing(2)                     # 两行间距

        # ====== 第一行：进度条 ======
        self._build_progress_row(main_layout)

        # ====== 第二行：控制按钮 ======
        self._build_control_row(main_layout)

    def _build_progress_row(self, parent_layout: QVBoxLayout) -> None:
        """构建进度条行：当前时间标签 — 进度滑块 — 总时长标签。"""
        row = QHBoxLayout()
        row.setSpacing(8)  # 控件之间的水平间距

        # 当前播放时间标签（右对齐）
        self.time_current = QLabel("00:00", self)
        self.time_current.setFixedWidth(55)                                # 固定宽度对齐
        self.time_current.setAlignment(Qt.AlignRight | Qt.AlignVCenter)   # 水平右对齐 + 垂直居中
        row.addWidget(self.time_current)

        # 进度条滑块（水平方向）
        self.progress_slider = QSlider(Qt.Horizontal, self)
        self.progress_slider.setRange(0, 0)     # 初始 range 为 0（等加载歌曲后 update_now_playing 更新）
        self.progress_slider.setValue(0)         # 初始位置 0
        self.progress_slider.setSingleStep(1)    # 方向键步长 1 秒
        self.progress_slider.setPageStep(10)     # PageUp/Down 步长 10 秒
        # 拖拽事件处理：按下→暂停自动更新；松开→发射 progress_seek；移动→实时更新时间标签
        self.progress_slider.sliderPressed.connect(self._on_progress_pressed)
        self.progress_slider.sliderReleased.connect(self._on_progress_released)
        self.progress_slider.sliderMoved.connect(self._on_progress_moved)
        row.addWidget(self.progress_slider, stretch=1)  # stretch=1 占满剩余宽度

        # 总时长标签（左对齐）
        self.time_total = QLabel("00:00", self)
        self.time_total.setFixedWidth(55)
        self.time_total.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        row.addWidget(self.time_total)

        parent_layout.addLayout(row)

    def _build_control_row(self, parent_layout: QVBoxLayout) -> None:
        """构建控制按钮行：歌曲信息 + 播放控制 + 音量控制。"""
        row = QHBoxLayout()
        row.setSpacing(10)

        # ---- 左侧：歌曲信息（歌名 + 歌手）----
        info_layout = QVBoxLayout()
        info_layout.setSpacing(0)
        self.label_title = QLabel("未在播放", self)     # 歌名（播放后更新）
        self.label_artist = QLabel("", self)            # 歌手名
        info_layout.addWidget(self.label_title)
        info_layout.addWidget(self.label_artist)
        row.addLayout(info_layout)
        row.addStretch(1)  # 弹性空间，将按钮组推到中间

        # ---- 中间：播放控制按钮组 ----
        controls = QHBoxLayout()
        controls.setSpacing(4)

        # 播放模式按钮（🔁 顺序 → 🔂 单曲循环 → 🔀 随机）
        self.btn_mode = self._make_button("🔁", "播放模式", 38, 38)
        self.btn_mode.clicked.connect(self.mode_btn_clicked.emit)  # 直接转发信号
        controls.addWidget(self.btn_mode)

        controls.addSpacing(14)  # 模式与上一首之间间距

        # 上一首按钮
        self.btn_prev = self._make_button("⏮", "上一首", 42, 42)
        self.btn_prev.clicked.connect(self.btn_prev_clicked.emit)  # 直接转发
        controls.addWidget(self.btn_prev)

        # 播放/暂停按钮（大按钮，52px）
        self.btn_play = self._make_button("▶", "播放/暂停", 52, 52)
        self.btn_play.clicked.connect(self._on_play_pause_clicked)
        controls.addWidget(self.btn_play)

        # 下一首按钮
        self.btn_next = self._make_button("⏭", "下一首", 42, 42)
        self.btn_next.clicked.connect(self.btn_next_clicked.emit)  # 直接转发
        controls.addWidget(self.btn_next)

        controls.addSpacing(14)  # 下一首与音量之间间距

        # 音量图标（根据音量值动态变化：🔇 🔈 🔉 🔊）
        self.label_volume_icon = QLabel("🔊", self)
        controls.addWidget(self.label_volume_icon)

        # 音量滑块（水平方向，0-100）
        self.volume_slider = QSlider(Qt.Horizontal, self)
        self.volume_slider.setRange(0, 100)     # 音量范围：0~100
        self.volume_slider.setValue(70)          # 默认音量 70
        self.volume_slider.setFixedWidth(130)    # 固定宽度防止挤压按钮
        self.volume_slider.setSingleStep(5)      # 方向键步长 5
        self.volume_slider.setPageStep(10)       # PageUp/Down 步长 10
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        controls.addWidget(self.volume_slider)

        row.addLayout(controls)
        row.addStretch(1)  # 弹性空间

        parent_layout.addLayout(row)

    def _make_button(self, text: str, tooltip: str, w: int, h: int) -> QPushButton:
        """统一创建控制栏按钮。"""
        btn = QPushButton(text, self)
        btn.setFixedSize(w, h)                   # 固定尺寸
        btn.setToolTip(tooltip)                  # 悬停提示
        btn.setCursor(Qt.PointingHandCursor)     # 鼠标指针变为手型
        btn.setFlat(True)                        # 扁平样式（无边框，QSS 控制外观）
        return btn

    def _apply_style(self) -> None:
        """应用粉白少女风 QSS 样式。"""
        self.setStyleSheet(f"""
            ControlBarWidget {{
                background-color: {COLORS.BG_MEDIUM};    /* 纯白背景 */
                border-top: 2px solid {COLORS.PRIMARY_PINK};  /* 顶部玫红分隔线 */
            }}
            QLabel {{
                color: {COLORS.TEXT_PRIMARY};            /* 深紫褐色文字 */
                {FONTS.get_font(14)}
            }}
            QPushButton {{
                color: {COLORS.PRIMARY_PINK};            /* 按钮默认玫红色 */
                background-color: transparent;           /* 透明背景 */
                border: none;
                border-radius: 4px;
                {FONTS.get_font(20)}                     /* 按钮emoji字体较大 */
            }}
            QPushButton:hover {{
                background-color: {COLORS.BG_LIGHT};     /* 悬停淡粉背景 */
                color: {COLORS.PRIMARY_PINK_DARK};       /* 悬停深玫红 */
            }}
            QPushButton:pressed {{
                background-color: {COLORS.PRIMARY_PINK}; /* 按下玫红背景 */
                color: #FFFFFF;                           /* 按下白色文字 */
            }}
            QSlider::groove:horizontal {{
                background: {COLORS.PROGRESS_BG};        /* 滑槽淡粉色 */
                height: 6px;                             /* 滑槽高度 */
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: {COLORS.PRIMARY_PINK};       /* 滑块手柄玫红色 */
                width: 14px; height: 14px;
                margin: -4px 0;                          /* 垂直居中 */
                border-radius: 7px;                      /* 圆形手柄 */
            }}
            QSlider::handle:horizontal:hover {{
                background: {COLORS.PRIMARY_PINK_DARK};  /* 悬停深玫红 */
                width: 18px; height: 18px;               /* 悬停时放大 */
                margin: -6px 0;
                border-radius: 9px;
            }}
            QSlider::sub-page:horizontal {{
                background: {COLORS.PRIMARY_PINK};       /* 已播放部分玫红色 */
                border-radius: 3px;
            }}
        """)

        # 歌曲标题：粉色粗体突出显示
        self.label_title.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(17, bold=True)}"
        )
        # 歌手名：灰粉次要文字
        self.label_artist.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; {FONTS.get_font(13)}"
        )

    # ========================  事件处理  ========================

    def _on_play_pause_clicked(self) -> None:
        """播放/暂停按钮点击：发射信号。图标切换由 toggle_play_icon() 处理。"""
        self.btn_play_pause_clicked.emit()

    def _on_volume_changed(self, value: int) -> None:
        """音量滑块值变化：发射 volume_changed 信号 + 更新音量图标。
        value 0→🔇, 1-29→🔈, 30-69→🔉, 70+→🔊
        """
        self.volume_changed.emit(value)
        if value == 0:
            self.label_volume_icon.setText("🔇")
        elif value < 30:
            self.label_volume_icon.setText("🔈")
        elif value < 70:
            self.label_volume_icon.setText("🔉")
        else:
            self.label_volume_icon.setText("🔊")

    def _on_progress_pressed(self) -> None:
        """用户按下进度条滑块：设置 _is_seeking=True，阻止 update_progress 覆盖位置。"""
        self._is_seeking = True

    def _on_progress_released(self) -> None:
        """用户松开进度条滑块：取消 _is_seeking 标志 + 发射 progress_seek 跳转到目标位置。"""
        self._is_seeking = False
        seconds = self.progress_slider.value()   # 用户拖拽到的目标秒数
        self.progress_seek.emit(seconds)         # 发射信号给 main.py → player.seek()

    def _on_progress_moved(self, value: int) -> None:
        """拖拽进度条过程中实时更新时间标签。"""
        m, s = divmod(value, 60)                # 秒 → 分:秒
        self.time_current.setText(f"{m:02d}:{s:02d}")

    # ========================  公开方法（供 main.py 调用） ========================

    def update_progress(self, seconds: int) -> None:
        """
        更新进度条位置和时间标签。由播放器 position_changed 信号驱动，每 100ms 调用一次。

        Args:
            seconds: 当前播放秒数（绝对位置，含 seek 偏移）

        注意：用户拖拽进度条时（_is_seeking=True）不更新滑块，防止拖拽时回弹。
        """
        if self._is_seeking:
            return  # 用户正在拖拽，跳过

        # blockSignals 防止滑块值变化时触发 valueChanged 信号形成循环
        self.progress_slider.blockSignals(True)
        self.progress_slider.setValue(seconds)
        self.progress_slider.blockSignals(False)

        # 更新时间标签
        m, s = divmod(seconds, 60)
        self.time_current.setText(f"{m:02d}:{s:02d}")

    def update_now_playing(self, song: dict) -> None:
        """
        更新歌曲信息显示。由播放器 playback_started 信号驱动。

        Args:
            song: 当前播放的 SongDict

        关键修复：即使 duration=0 也设置 slider.setRange(0, max(1, duration))，
        防止滑块物理锁死无法拖拽。
        """
        title = song.get("title", "未知")
        artist = song.get("artist", "未知")
        self.label_title.setText(f"🎵 {title}")   # 歌名显示
        self.label_artist.setText(artist)          # 歌手显示

        # 更新进度条范围
        duration = song.get("duration", 0)

        # 如果时长未知（duration=0），尝试用 pygame 实时读取
        if duration <= 0:
            try:
                import pygame.mixer as _mixer
                file_path = song.get("file_path", "")
                if file_path and _mixer.get_init() is not None:
                    snd = _mixer.Sound(file_path)
                    raw_len = snd.get_length()
                    if raw_len > 0:
                        duration = int(raw_len)
            except Exception:
                pass

        self._duration = max(duration, 0)
        # 关键修复：即使 duration=0 也设置 range(0, max(duration,1))，滑块不会锁死
        slider_max = max(duration, 1)
        self.progress_slider.setRange(0, slider_max)
        self.progress_slider.setValue(0)           # 从头开始

        # 格式化总时长标签
        if self._duration > 0:
            m, s = divmod(self._duration, 60)
            self.time_total.setText(f"{m:02d}:{s:02d}")
        else:
            self.time_total.setText("--:--")       # 未知时长占位
        self.time_current.setText("00:00")         # 当前时间归零

    def toggle_play_icon(self, paused: bool) -> None:
        """
        切换播放/暂停按钮图标。由播放器 playback_paused 信号驱动。

        Args:
            paused: True=已暂停（显示▶）, False=播放中（显示⏸）
        """
        self._is_playing = not paused
        self.btn_play.setText("⏸" if self._is_playing else "▶")

    def reset_ui(self) -> None:
        """停止播放时重置 UI。由播放器 playback_stopped 信号驱动。"""
        self._is_playing = False
        self.btn_play.setText("▶")                 # 恢复播放图标
        self.label_title.setText("未在播放")        # 清空歌名
        self.label_artist.setText("")              # 清空歌手
        self.progress_slider.setRange(0, 0)        # 进度条归零
        self.progress_slider.setValue(0)
        self.time_current.setText("00:00")
        self.time_total.setText("00:00")
        self._duration = 0                         # 重置时长

    def update_mode_display(self, mode: PLAY_MODE) -> None:
        """
        更新播放模式按钮图标。由播放器 mode_changed 信号驱动。

        Args:
            mode: PLAY_MODE 枚举值
        """
        self._current_mode = mode
        icons = {
            PLAY_MODE.SEQUENTIAL: "🔁",    # 顺序播放
            PLAY_MODE.SINGLE_LOOP: "🔂",   # 单曲循环
            PLAY_MODE.RANDOM: "🔀",        # 随机播放
        }
        self.btn_mode.setText(icons.get(mode, "🔁"))


# ============================================================================
#  独立运行测试（python control_bar.py 即可运行）
# ============================================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)

    # 设置粉白主题调色板
    from PyQt5.QtGui import QPalette
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS.BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(COLORS.TEXT_PRIMARY))
    app.setPalette(palette)

    w = ControlBarWidget()
    w.setWindowTitle("底部控制栏 — 独立测试")

    # 测试信号连接
    w.btn_play_pause_clicked.connect(lambda: print("[测试] 播放/暂停"))
    w.btn_next_clicked.connect(lambda: print("[测试] 下一首"))
    w.btn_prev_clicked.connect(lambda: print("[测试] 上一首"))
    w.volume_changed.connect(lambda v: print(f"[测试] 音量: {v}"))
    w.progress_seek.connect(lambda s: print(f"[测试] 跳转到: {s}s"))
    w.mode_btn_clicked.connect(lambda: print("[测试] 切换模式"))

    # 模拟播放一首歌
    test_song = {"title": "晴天", "artist": "周杰伦", "duration": 269,
                 "file_path": "", "lrc_path": "", "cover_path": ""}
    w.update_now_playing(test_song)  # 更改进度条范围为 0-269

    from PyQt5.QtCore import QTimer

    def simulate_progress():
        """模拟播放进度前进：每秒+1"""
        if w._is_seeking:
            return                        # 用户拖拽时暂停模拟
        val = w.progress_slider.value()
        if val < 269:
            w.update_progress(val + 1)    # 前进 1 秒
        else:
            timer.stop()

    timer = QTimer()
    timer.timeout.connect(simulate_progress)
    timer.start(100)  # 每 100ms 模拟一次（与真实播放器同步频率）

    w.show()
    sys.exit(app.exec_())
