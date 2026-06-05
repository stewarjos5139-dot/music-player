"""
===============================================================================
  底部播放控制栏  control_bar.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 底部常驻播放控制区：播放/暂停、上一首、下一首、进度条、音量、模式切换。
    2. 所有按钮发射信号，由 main.py 连接到播放器核心方法。
    3. 接收播放器信号，实时更新进度条、歌曲信息、播放状态图标。

  信号约定（UI → 外部）：
    btn_play_pause_clicked  - 播放/暂停按钮
    btn_next_clicked        - 下一首按钮
    btn_prev_clicked        - 上一首按钮
    volume_changed(int)     - 音量滑块变化（0-100）
    progress_seek(int)      - 进度条拖拽/点击目标秒数
    mode_btn_clicked        - 播放模式切换按钮

  公开方法（外部 → UI）：
    update_progress(int)    - 更新进度条位置
    update_now_playing(dict) - 更新歌曲信息显示
    toggle_play_icon(bool)  - 切换播放/暂停图标
    reset_ui()              - 停止时重置
    update_mode_display(PLAY_MODE) - 更新模式图标

  作者：3号 — 秦梦晴
===============================================================================
"""

import sys
from typing import Optional

from PyQt5.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QPushButton,
    QSlider,
    QLabel,
    QApplication,
    QSizePolicy,
)
from PyQt5.QtCore import pyqtSignal, Qt
from PyQt5.QtGui import QFont, QPalette, QColor

from config import COLORS, FONTS, PLAY_MODE


class ControlBarWidget(QWidget):
    """
    底部播放控制栏。

    布局结构（水平）：
      ┌──────────────────────────────────────────────────────────────────┐
      │ 🎵 歌名 - 歌手    │ ⏮  ⏯  ⏭ │ 00:00 ──●── 03:45 │ 🔊━│ 🔄 │
      └──────────────────────────────────────────────────────────────────┘
    """

    # ========================  信号定义  ========================

    btn_play_pause_clicked = pyqtSignal()
    btn_next_clicked = pyqtSignal()
    btn_prev_clicked = pyqtSignal()
    volume_changed = pyqtSignal(int)
    progress_seek = pyqtSignal(int)
    mode_btn_clicked = pyqtSignal()

    # ========================  初始化  ========================

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self._is_playing: bool = False        # 当前是否正在播放（用于图标切换）
        self._is_seeking: bool = False        # 用户是否正在拖拽进度条
        self._duration: int = 0               # 当前歌曲总时长（秒）
        self._current_mode: PLAY_MODE = PLAY_MODE.SEQUENTIAL

        self._init_ui()
        self._apply_style()

    # ========================  UI 搭建  ========================

    def _init_ui(self) -> None:
        """构建控制栏界面。"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 4, 8, 4)
        main_layout.setSpacing(2)

        # ====== 第一行：进度条 ======
        self._build_progress_row(main_layout)

        # ====== 第二行：控制按钮 ======
        self._build_control_row(main_layout)

    def _build_progress_row(self, parent_layout: QVBoxLayout) -> None:
        """构建进度条行：当前时间 — 进度条 — 总时长。"""
        row = QHBoxLayout()
        row.setSpacing(8)

        # 当前时间标签
        self.time_current = QLabel("00:00", self)
        self.time_current.setFixedWidth(55)
        self.time_current.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row.addWidget(self.time_current)

        # 进度条
        self.progress_slider = QSlider(Qt.Horizontal, self)
        self.progress_slider.setRange(0, 0)  # 初始 range 为 0，等加载歌曲后更新
        self.progress_slider.setValue(0)
        self.progress_slider.setSingleStep(1)
        self.progress_slider.setPageStep(10)
        # 拖拽事件处理
        self.progress_slider.sliderPressed.connect(self._on_progress_pressed)
        self.progress_slider.sliderReleased.connect(self._on_progress_released)
        self.progress_slider.sliderMoved.connect(self._on_progress_moved)
        row.addWidget(self.progress_slider, stretch=1)

        # 总时长标签
        self.time_total = QLabel("00:00", self)
        self.time_total.setFixedWidth(55)
        self.time_total.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        row.addWidget(self.time_total)

        parent_layout.addLayout(row)

    def _build_control_row(self, parent_layout: QVBoxLayout) -> None:
        """构建控制按钮行。"""
        row = QHBoxLayout()
        row.setSpacing(10)

        # ---- 左侧：歌曲信息 ----
        info_layout = QVBoxLayout()
        info_layout.setSpacing(0)
        self.label_title = QLabel("未在播放", self)
        self.label_artist = QLabel("", self)
        info_layout.addWidget(self.label_title)
        info_layout.addWidget(self.label_artist)
        row.addLayout(info_layout)
        row.addStretch(1)

        # ---- 中间：播放控制按钮 ----
        controls = QHBoxLayout()
        controls.setSpacing(4)

        # 播放模式按钮
        self.btn_mode = self._make_button("🔁", "播放模式", 38, 38)
        self.btn_mode.clicked.connect(self.mode_btn_clicked.emit)
        controls.addWidget(self.btn_mode)

        controls.addSpacing(14)

        # 上一首
        self.btn_prev = self._make_button("⏮", "上一首", 42, 42)
        self.btn_prev.clicked.connect(self.btn_prev_clicked.emit)
        controls.addWidget(self.btn_prev)

        # 播放/暂停（大按钮）
        self.btn_play = self._make_button("▶", "播放/暂停", 52, 52)
        self.btn_play.clicked.connect(self._on_play_pause_clicked)
        controls.addWidget(self.btn_play)

        # 下一首
        self.btn_next = self._make_button("⏭", "下一首", 42, 42)
        self.btn_next.clicked.connect(self.btn_next_clicked.emit)
        controls.addWidget(self.btn_next)

        controls.addSpacing(14)

        # 音量图标
        self.label_volume_icon = QLabel("🔊", self)
        controls.addWidget(self.label_volume_icon)

        # 音量滑块
        self.volume_slider = QSlider(Qt.Horizontal, self)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(70)
        self.volume_slider.setFixedWidth(130)
        self.volume_slider.setSingleStep(5)
        self.volume_slider.setPageStep(10)
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        controls.addWidget(self.volume_slider)

        row.addLayout(controls)
        row.addStretch(1)

        # ---- 右侧：占位（可放收藏按钮等） ----
        row.addStretch(1)

        parent_layout.addLayout(row)

    def _make_button(self, text: str, tooltip: str, w: int, h: int) -> QPushButton:
        """统一创建控制栏按钮。"""
        btn = QPushButton(text, self)
        btn.setFixedSize(w, h)
        btn.setToolTip(tooltip)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFlat(True)
        return btn

    def _apply_style(self) -> None:
        """应用粉白风格样式。"""
        self.setStyleSheet(f"""
            ControlBarWidget {{
                background-color: {COLORS.BG_MEDIUM};
                border-top: 2px solid {COLORS.PRIMARY_PINK};
            }}
            QLabel {{
                color: {COLORS.TEXT_PRIMARY};
                {FONTS.get_font(14)}
            }}
            QPushButton {{
                color: {COLORS.PRIMARY_PINK};
                background-color: transparent;
                border: none;
                border-radius: 4px;
                {FONTS.get_font(20)}
            }}
            QPushButton:hover {{
                background-color: {COLORS.BG_LIGHT};
                color: {COLORS.PRIMARY_PINK_DARK};
            }}
            QPushButton:pressed {{
                background-color: {COLORS.PRIMARY_PINK};
                color: #FFFFFF;
            }}
            QSlider::groove:horizontal {{
                background: {COLORS.PROGRESS_BG};
                height: 6px;
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: {COLORS.PRIMARY_PINK};
                width: 14px;
                height: 14px;
                margin: -4px 0;
                border-radius: 7px;
            }}
            QSlider::handle:horizontal:hover {{
                background: {COLORS.PRIMARY_PINK_DARK};
                width: 18px;
                height: 18px;
                margin: -6px 0;
                border-radius: 9px;
            }}
            QSlider::sub-page:horizontal {{
                background: {COLORS.PRIMARY_PINK};
                border-radius: 3px;
            }}
        """)

        # 歌曲标题特殊样式
        self.label_title.setStyleSheet(
            f"color: {COLORS.PRIMARY_PINK}; {FONTS.get_font(17, bold=True)}"
        )
        self.label_artist.setStyleSheet(
            f"color: {COLORS.TEXT_SECONDARY}; {FONTS.get_font(13)}"
        )

    # ========================  事件处理  ========================

    def _on_play_pause_clicked(self) -> None:
        """播放/暂停按钮点击时：切换图标 + 发射信号。"""
        self.btn_play_pause_clicked.emit()
        # 图标切换由 toggle_play_icon() 方法处理（播放器信号驱动）

    def _on_volume_changed(self, value: int) -> None:
        """音量滑块变化时发射信号并更新图标。"""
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
        """用户按下进度条时，暂停自动更新。"""
        self._is_seeking = True

    def _on_progress_released(self) -> None:
        """用户松开进度条时，跳转到目标位置。"""
        self._is_seeking = False
        seconds = self.progress_slider.value()
        self.progress_seek.emit(seconds)

    def _on_progress_moved(self, value: int) -> None:
        """拖拽过程中实时更新时间标签。"""
        m, s = divmod(value, 60)
        self.time_current.setText(f"{m:02d}:{s:02d}")

    # ========================  公开方法（供 main.py 调用）  ========================

    def update_progress(self, seconds: int) -> None:
        """
        更新进度条位置（由播放器 position_changed 信号驱动）。

        Args:
            seconds: 当前播放秒数
        """
        if self._is_seeking:
            return  # 用户正在拖拽，不覆盖

        self.progress_slider.blockSignals(True)
        self.progress_slider.setValue(seconds)
        self.progress_slider.blockSignals(False)

        m, s = divmod(seconds, 60)
        self.time_current.setText(f"{m:02d}:{s:02d}")

    def update_now_playing(self, song: dict) -> None:
        """
        更新歌曲信息显示（由播放器 playback_started 信号驱动）。

        Args:
            song: 当前播放的 SongDict
        """
        title = song.get("title", "未知")
        artist = song.get("artist", "未知")
        self.label_title.setText(f"🎵 {title}")
        self.label_artist.setText(artist)

        # 更新进度条范围
        duration = song.get("duration", 0)

        # 如果时长未知，在播放时尝试实时读取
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
        # 关键修复：即使 duration=0 也设置非零范围，防止滑块锁死
        slider_max = max(duration, 1)
        self.progress_slider.setRange(0, slider_max)
        self.progress_slider.setValue(0)

        m, s = divmod(self._duration, 60) if self._duration > 0 else (0, 0)
        self.time_total.setText(f"{m:02d}:{s:02d}" if self._duration > 0 else "--:--")
        self.time_current.setText("00:00")

    def toggle_play_icon(self, paused: bool) -> None:
        """
        切换播放/暂停按钮图标（由播放器 playback_paused 信号驱动）。

        Args:
            paused: True=显示播放图标, False=显示暂停图标
        """
        self._is_playing = not paused
        self.btn_play.setText("⏸" if self._is_playing else "▶")

    def reset_ui(self) -> None:
        """停止播放时重置 UI（由播放器 playback_stopped 信号驱动）。"""
        self._is_playing = False
        self.btn_play.setText("▶")
        self.label_title.setText("未在播放")
        self.label_artist.setText("")
        self.progress_slider.setRange(0, 0)
        self.progress_slider.setValue(0)
        self.time_current.setText("00:00")
        self.time_total.setText("00:00")
        self._duration = 0

    def update_mode_display(self, mode: PLAY_MODE) -> None:
        """
        更新播放模式按钮图标（由播放器 mode_changed 信号驱动）。

        Args:
            mode: PLAY_MODE 枚举值
        """
        self._current_mode = mode
        icons = {
            PLAY_MODE.SEQUENTIAL: "🔁",
            PLAY_MODE.SINGLE_LOOP: "🔂",
            PLAY_MODE.RANDOM: "🔀",
        }
        self.btn_mode.setText(icons.get(mode, "🔁"))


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

    w = ControlBarWidget()
    w.setWindowTitle("4号 — 底部播放控制栏（独立测试）")

    # 测试信号
    w.btn_play_pause_clicked.connect(lambda: print("[测试] 播放/暂停"))
    w.btn_next_clicked.connect(lambda: print("[测试] 下一首"))
    w.btn_prev_clicked.connect(lambda: print("[测试] 上一首"))
    w.volume_changed.connect(lambda v: print(f"[测试] 音量: {v}"))
    w.progress_seek.connect(lambda s: print(f"[测试] 跳转到: {s}s"))
    w.mode_btn_clicked.connect(lambda: print("[测试] 切换模式"))

    # 模拟播放
    test_song = {"title": "晴天", "artist": "周杰伦", "duration": 269,
                 "file_path": "", "lrc_path": "", "cover_path": ""}
    w.update_now_playing(test_song)

    import time
    from PyQt5.QtCore import QTimer

    def simulate_progress():
        if w._is_seeking:
            return
        val = w.progress_slider.value()
        if val < 269:
            w.update_progress(val + 1)
        else:
            timer.stop()

    timer = QTimer()
    timer.timeout.connect(simulate_progress)
    timer.start(100)

    w.show()
    sys.exit(app.exec_())
