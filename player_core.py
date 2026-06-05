"""
===============================================================================
  底层播放器核心  player_core.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 封装 pygame.mixer 音频驱动，提供纯逻辑的音乐播放能力。
    2. 通过 PyQt 信号机制（pyqtSignal）向外广播播放状态，实现与 UI 的解耦。
    3. 维护播放器内部状态机（播放/暂停/停止 + 音量 + 播放进度）。

  ⚠️ 重要原则：
    - 本模块绝对不 import 任何 GUI 组件（不包含 QWidget / QLabel 等）。
    - 只暴露方法和信号，不关心调用方是什么 UI 框架（理论上可被任何 PyQt 项目复用）。
    - 所有可能失败的操作（如文件不存在）统一抛出异常，由上层（main.py / 6号）负责捕获并弹窗。

  信号机制运作原理（给组员的通俗解释）：
    ┌─────────────────────────────────────────────────────────────────┐
    │  player_core（本模块）                                          │
    │  ┌──────────┐    每隔 100ms 发射信号                            │
    │  │ QTimer   │──────────────────────►  position_changed(int)     │
    │  └──────────┘                      （当前播放秒数）               │
    │                                                                 │
    │  这个信号会被 main.py 中的"信号-槽连接代码"同时转发给：           │
    │    - 4号 底部控制栏 → 驱动进度条前进                              │
    │    - 5号 右侧歌词   → 根据秒数高亮当前歌词行                      │
    └─────────────────────────────────────────────────────────────────┘

  作者：1号 — 张涵博（总架构师）
===============================================================================
"""

import os
import random
from typing import Optional
#空值类型提示，表示某个变量可以是特定类型或 None
import pygame.mixer as mixer

from PyQt5.QtCore import QObject, QTimer, pyqtSignal

# 导入全局配置
from config import (
    POSITION_POLL_INTERVAL_MS,
    VOLUME_MIN,
    VOLUME_MAX,
    PLAY_MODE,
    SUPPORTED_AUDIO_EXTENSIONS,
)


# ============================================================================
#  歌曲数据字典类型别名（方便类型注解）
# ============================================================================
# 类型别名，全组统一。song_dict 在代码中随处可见，指的就是下面这个结构：
# {
#     "id": int, "title": str, "artist": str, "album": str,
#     "duration": int, "file_path": str, "lrc_path": str, "cover_path": str
# }
SongDict = dict


# ============================================================================
#  MusicPlayer  —  纯逻辑播放器核心类
# ============================================================================
class MusicPlayer(QObject):
    """
    纯逻辑音乐播放器。

    继承 QObject 的目的：
      - 获得 PyQt 的信号/槽能力（pyqtSignal）
      - 获得 QTimer 的定时器能力（用于进度轮询）
      - 但不依赖任何 QWidget 子类 —— 保持逻辑与视图分离
    """

    # ========================  自定义信号  ========================
    # 说明：这些信号在特定时机由本类内部发射（emit），
    #       外部（main.py）通过 .connect() 绑定槽函数来响应。

    position_changed = pyqtSignal(int)
    """
    播放进度变化信号。
    参数：int —— 当前播放到的秒数（0, 1, 2, ... duration）
    发射频率：每 100ms 一次（由内部 QTimer 驱动）
    """

    playback_started = pyqtSignal(dict)
    """
    新歌曲开始播放信号。
    参数：dict —— 当前播放的歌曲字典（SongDict 格式）
    发射时机：一首新歌成功加载并开始播放后
    """

    playback_paused = pyqtSignal(bool)
    """
    暂停状态变化信号。
    参数：bool —— True=已暂停, False=已恢复播放
    """

    playback_stopped = pyqtSignal()
    """播放停止信号（用户主动停止或歌曲自然结束）。"""

    mode_changed = pyqtSignal(PLAY_MODE)
    """
    播放模式变化信号。
    参数：PLAY_MODE 枚举值
    """

    # ========================  初始化  ========================

    def __init__(self, parent: Optional[QObject] = None):
        """
        初始化播放器核心。

        Args:
            parent: PyQt 父对象（通常传入 MainWindow 实例，方便 Qt 自动管理生命周期）
        """
        super().__init__(parent)

        # ---------- 初始化 pygame 音频混合器 ----------
        # frequency=44100: CD 音质采样率
        # size=-16: 16 位采样深度（带符号）
        # channels=2: 立体声
        # buffer=4096: 缓冲区大小（越小延迟越低，但太小吃 CPU）
        try:
            mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
            #frequency=44100：采样率 44.1kHz（CD 级）size=-16：16-bit 采样深度（负号表示 signed）channels=2：立体声buffer=4096：缓冲区，越小延迟越低但更吃 CPU，4096 是折中
            self._mixer_ok: bool = True
        except Exception as e:
            print(f"[player_core] 音频初始化失败: {e}")
            self._mixer_ok = False

        # ---------- 播放器核心状态 ----------
        self._current_song: Optional[SongDict] = None   # 当前歌曲字典（未加载时为 None）
        self._is_paused: bool = False                    # 是否处于暂停状态
        self._volume: int = 70                           # 当前音量（0-100）
        self._play_mode: PLAY_MODE = PLAY_MODE.SEQUENTIAL  # 当前播放模式
        self._playlist: list = []                        # 当前播放列表（SongDict 的列表）
        self._current_index: int = -1                    # 当前歌曲在播放列表中的索引

        # 恢复/暂停时的断点位置（pygame 暂停后 get_pos 会重置，需要手动记录）
        self._pause_position_ms: int = 0

        # seek 后的偏移量（pygame seek 后 get_pos() 从 0 重新开始，需加此偏移）
        self._seek_offset_ms: int = 0

        # ---------- 进度轮询定时器 ----------
        # 每隔 POSITION_POLL_INTERVAL_MS（默认 100ms）触发一次 _on_tick()
        self._timer = QTimer(self)
        self._timer.setInterval(POSITION_POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._on_tick)

        # 应用初始音量
        self._apply_volume()

    # ========================  内部工具方法  ========================

    def _apply_volume(self) -> None:
        """
        将 0-100 的音量值映射到 pygame 的 0.0-1.0 范围并应用。
        即使 mixer 初始化失败，调用此方法也不会崩溃。
        """
        if not self._mixer_ok:
            return
        scaled = VOLUME_MIN + (self._volume / 100.0) * (VOLUME_MAX - VOLUME_MIN)
        mixer.music.set_volume(scaled)

    def _validate_song_file(self, song: SongDict) -> None:
        """
        校验歌曲文件的合法性。

        Args:
            song: 歌曲字典

        Raises:
            FileNotFoundError: 音频文件不存在
            ValueError: 文件格式不支持
        """
        file_path = song.get("file_path", "")
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"音频文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        #读取文件扩展名并转换为小写，以便进行格式支持检查
        if ext not in SUPPORTED_AUDIO_EXTENSIONS:
            raise ValueError(
                f"不支持的音频格式 '{ext}'。支持的格式: {SUPPORTED_AUDIO_EXTENSIONS}"
            )

    def _load_and_play(self, file_path: str) -> None:
        """
        底层调用：加载音频文件并开始播放。

        Args:
            file_path: 音频文件绝对路径
        """
        mixer.music.load(file_path)
        mixer.music.play()

    def _on_tick(self) -> None:
        """
        定时器回调（每 100ms 触发一次）。
        读取 pygame 的当前播放毫秒数，换算为秒后发射 position_changed 信号。

        ⚠️ 关键：seek 之后 get_pos() 从 0 重新计数，需要用 _seek_offset_ms 补偿，
        确保发射的 position_changed 信号始终是绝对播放秒数。
        """
        if not self._mixer_ok or self._current_song is None:
            return

        # 暂停状态下：发射记录的断点位置
        if self._is_paused:
            seconds = self._pause_position_ms // 1000
            self.position_changed.emit(seconds)
            return

        # 播放中：pygame get_pos() + seek 偏移
        ms = mixer.music.get_pos()
        #if ms < 0:
            #return
        #AI喝晕了吧，把这个判断去掉，
        #导致歌曲结束后 get_pos() 返回 -1 时
        # 不发射 position_changed 信号，
        # 进度条停在最后一秒，
        # 歌词也不高亮最后一行了。
        # 现在改成即使 get_pos() < 0 也继续发射信号，
        # 这样就能确保进度条和歌词都能正确走到末尾了。

        absolute_ms = self._seek_offset_ms + ms
        seconds = absolute_ms // 1000
        self.position_changed.emit(seconds)

        # 检测歌曲是否自然播放完毕
        # pygame 中播放完毕后 get_pos() 会返回 -1 且 get_busy() 为 False
        if not self._is_paused and not mixer.music.get_busy() and ms < 0:
            # 确保进度走到歌曲末尾
            if self._current_song:
                total_sec = self._current_song.get("duration", 0)
                self.position_changed.emit(total_sec)
            self._on_song_finished()

    def _on_song_finished(self) -> None:
        """
        歌曲自然播放完毕时的处理逻辑。
        根据当前的 play_mode 决定下一首行为。
        """
        if self._play_mode == PLAY_MODE.SINGLE_LOOP:
            # 单曲循环：重新播放当前歌曲
            if self._current_song:
                self.play(self._current_song)
        elif self._play_mode == PLAY_MODE.SEQUENTIAL:
            # 顺序播放：播放列表中的下一首
            self._play_next()
        elif self._play_mode == PLAY_MODE.RANDOM:
            # 随机播放：从列表中随机选一首
            self._play_random()

    def _play_next(self) -> None:
        """切换到播放列表中的下一首。"""
        if not self._playlist:
            return
        self._current_index = (self._current_index + 1) % len(self._playlist)
        next_song = self._playlist[self._current_index]
        try:
            self.play(next_song)
        except (FileNotFoundError, ValueError) as e:
            print(f"[player_core] 切歌失败: {e}")
            self.playback_stopped.emit()

    def _play_previous(self) -> None:
        """切换到播放列表中的上一首。"""
        if not self._playlist:
            return
        self._current_index = (self._current_index - 1) % len(self._playlist)
        prev_song = self._playlist[self._current_index]
        try:
            self.play(prev_song)
        except (FileNotFoundError, ValueError) as e:
            print(f"[player_core] 切歌失败: {e}")
            self.playback_stopped.emit()

    def _play_random(self) -> None:
        """从播放列表中随机选择一首播放。"""
        if not self._playlist:
            return
        self._current_index = random.randint(0, len(self._playlist) - 1)
        next_song = self._playlist[self._current_index]
        try:
            self.play(next_song)
        except (FileNotFoundError, ValueError) as e:
            print(f"[player_core] 随机切歌失败: {e}")
            self.playback_stopped.emit()

    # ========================  核心播放控制接口（公有 API）  ========================

    def play(self, song: SongDict) -> None:
        """
        播放指定歌曲。

        流程：
          1. 校验文件存在性与格式合法性
          2. 停止当前播放（如有）
          3. 加载新文件并播放
          4. 更新内部状态
          5. 发射 playback_started 信号
          6. 启动进度轮询定时器

        Args:
            song: 歌曲字典（必须符合 SongDict 规范）

        Raises:
            FileNotFoundError: 音频文件不存在时抛出，
                               由上层（main.py / 6号）捕获并调用弹窗。
            ValueError: 音频格式不支持时抛出。
        """
        # Step 1: 校验
        self._validate_song_file(song)
        file_path = song["file_path"]

        if not self._mixer_ok:
            print("[player_core] 音频系统未就绪，无法播放。")
            return

        # Step 2: 停止当前播放
        self.stop()

        # Step 3: 加载并播放
        try:
            self._load_and_play(file_path)
        except Exception as e:
            raise RuntimeError(f"音频加载失败: {file_path} — {e}")

        # Step 4: 更新状态
        self._current_song = song
        self._is_paused = False
        self._pause_position_ms = 0
        self._seek_offset_ms = 0

        # Step 5: 发射信号
        self.playback_started.emit(song)

        # Step 6: 启动定时器（如果尚未启动）
        if not self._timer.isActive():
            self._timer.start()

    def toggle_pause(self) -> None:
        """
        切换播放 / 暂停状态。

        实现细节：
          - 当前正在播放 → 暂停，记录当前进度位置
          - 当前已暂停   → 从断点位置恢复播放
          - 没有歌曲在播 → 什么也不做
        """
        if not self._mixer_ok or self._current_song is None:
            return

        if self._is_paused:
            # ----- 从暂停恢复 -----
            mixer.music.unpause()
            self._is_paused = False
            self.playback_paused.emit(False)
        else:
            # ----- 进入暂停 -----
            # 记录绝对暂停位置（get_pos + seek 偏移）
            raw_pos = mixer.music.get_pos()
            self._pause_position_ms = self._seek_offset_ms + max(0, raw_pos)
            mixer.music.pause()
            self._is_paused = True
            self.playback_paused.emit(True)

    def stop(self) -> None:
        """
        停止播放。
        清空当前歌曲引用，停止定时器，发射停止信号。
        """
        if not self._mixer_ok:
            return

        mixer.music.stop()
        mixer.music.unload()  # 释放当前加载的音频资源
        self._timer.stop()

        if self._current_song is not None:
            self._current_song = None
            self._is_paused = False
            self._pause_position_ms = 0
            self._seek_offset_ms = 0
            self.playback_stopped.emit()

    def set_volume(self, value: int) -> None:
        """
        设置播放音量。

        Args:
            value: 音量值，范围 0-100（int）。
                   超出范围会自动钳位。
        """
        self._volume = max(0, min(100, value))
        self._apply_volume()

    def seek(self, seconds: int) -> None:
        """
        跳转到指定播放位置（快进/快退）。

        Args:
            seconds: 目标秒数（0 到 duration 之间）
        """
        if not self._mixer_ok or self._current_song is None:
            return

        duration = self._current_song.get("duration", 0)
        # duration=0 时不限制范围，允许用户拖拽跳转
        if duration > 0:
            target_sec = max(0, min(seconds, duration))
            # 将 seconds 的值安全地限制在 [0, duration] 区间内。
        else:
            target_sec = max(0, seconds)
        target_ms = target_sec * 1000

        file_path = self._current_song["file_path"]
        was_paused = self._is_paused

        mixer.music.stop()
        mixer.music.load(file_path)
        mixer.music.play(start=target_sec)  # pygame 2.0+ 支持 start 参数

        # 关键：记录 seek 偏移量，确保 _on_tick 中发射绝对位置
        self._seek_offset_ms = target_ms

        if was_paused:
            mixer.music.pause()
            self._pause_position_ms = target_ms
        else:
            self._pause_position_ms = 0

        self.position_changed.emit(target_sec)

    # ========================  播放列表管理接口  ========================

    def set_playlist(self, songs: list, start_index: int = 0, auto_play: bool = False) -> None:
        """
        设置当前播放列表。默认不自动播放（auto_play=False），
        仅将列表数据和索引写入内部状态。

        Args:
            songs: SongDict 列表
            start_index: 起始索引（默认 0 即第一首）
            auto_play: 是否自动开始播放第一首（默认 False，仅加载列表）
        """
        if not songs:
            return

        self._playlist = songs
        self._current_index = start_index

        if auto_play:
            try:
                self.play(songs[start_index])
            except (FileNotFoundError, ValueError, RuntimeError) as e:
                print(f"[player_core] 播放列表首曲加载失败: {e}")

    def append_to_playlist(self, song: SongDict) -> None:
        """向当前播放列表末尾追加一首歌。"""
        self._playlist.append(song)
        if self._current_index < 0:
            self._current_index = 0

    def remove_from_playlist(self, index: int) -> None:
        """
        从播放列表中移除指定索引的歌曲。
        如果移除的是正在播放的歌曲，则停止播放。
        """
        if 0 <= index < len(self._playlist):
            removed = self._playlist.pop(index)
            if self._current_song and self._current_song.get("id") == removed.get("id"):
                self.stop()
            # 调整当前索引
            if index < self._current_index:
                self._current_index -= 1

    def set_play_mode(self, mode: PLAY_MODE) -> None:
        """
        切换播放模式。

        Args:
            mode: PLAY_MODE 枚举值
        """
        self._play_mode = mode
        self.mode_changed.emit(mode)

    def cycle_play_mode(self) -> PLAY_MODE:
        """
        循环切换播放模式（顺序 → 单曲循环 → 随机 → 顺序 ...）。
        返回切换后的模式。
        """
        modes = list(PLAY_MODE)
        idx = modes.index(self._play_mode)
        next_mode = modes[(idx + 1) % len(modes)]
        self.set_play_mode(next_mode)
        return next_mode

    # ========================  属性访问器  ========================

    @property
    def current_song(self) -> Optional[SongDict]:
        """获取当前播放的歌曲字典（只读）。"""
        return self._current_song

    @property
    def is_paused(self) -> bool:
        """获取当前暂停状态（只读）。"""
        return self._is_paused

    @property
    def is_playing(self) -> bool:
        """是否正在播放（即已加载歌曲且未暂停）。"""
        return self._current_song is not None and not self._is_paused

    @property
    def volume(self) -> int:
        """获取当前音量值 0-100（只读）。"""
        return self._volume

    @property
    def play_mode(self) -> PLAY_MODE:
        """获取当前播放模式（只读）。"""
        return self._play_mode

    @property
    def playlist(self) -> list:
        """获取当前播放列表的副本（只读）。"""
        return list(self._playlist)

    @property
    def current_index(self) -> int:
        """获取当前歌曲在播放列表中的索引（只读）。"""
        return self._current_index

    def get_current_position(self) -> int:
        """
        获取当前播放位置（绝对秒数）。
        供外部直接调用（不依赖信号机制），例如 4 号同学初始化进度条时使用。
        """
        if not self._mixer_ok or self._current_song is None:
            return 0
        if self._is_paused:
            return self._pause_position_ms // 1000
        raw_ms = mixer.music.get_pos()
        return (self._seek_offset_ms + max(0, raw_ms)) // 1000

    def get_duration(self) -> int:
        """
        获取当前歌曲总时长（秒）。

        Returns:
            int: 歌曲总时长，如果没有加载歌曲则返回 0。
        """
        if self._current_song is None:
            return 0
        return self._current_song.get("duration", 0)

    # ========================  资源清理  ========================

    def shutdown(self) -> None:
        """
        安全关闭播放器，释放所有资源。
        应在应用程序退出前调用。
        """
        self._timer.stop()
        if self._mixer_ok:
            mixer.music.stop()
            mixer.music.unload()
            mixer.quit()
        self._current_song = None
        print("[player_core] 播放器已安全关闭。")
