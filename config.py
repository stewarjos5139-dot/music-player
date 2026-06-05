"""
===============================================================================
  全局配置文件  config.py  —  酷我音乐盒仿制项目
  ===============================================================================
  职责：
    1. 为全组（1号~6号）提供统一的项目路径常量，所有文件读写都基于此文件。
    2. 定义 UI 视觉常量（配色、字体、窗口尺寸），保证界面风格统一。
    3. 定义播放模式枚举，供 player_core 和 UI 模块共同引用。

  使用方式（其他组员）：
    from config import COLORS, FONTS, WINDOW_SIZE, PLAY_MODE, get_path

  作者：1号 — 张涵博（总架构师）
===============================================================================
"""

import os
import sys
from enum import Enum, unique


# ============================================================================
#  一、项目路径常量
# ============================================================================
# 说明：所有路径都基于"项目根目录"动态计算，不硬编码绝对路径，
#       确保项目拷贝到任意机器上都能正常运行。
#       兼容 PyInstaller 打包：打包后 sys.executable 指向 exe 所在目录。

def _get_project_root() -> str:
    """获取项目根目录，兼容 PyInstaller 打包。"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后运行
        return os.path.dirname(sys.executable)
    else:
        # 正常 Python 解释器运行
        return os.path.dirname(os.path.abspath(__file__))

PROJECT_ROOT: str = _get_project_root()

# 资源根目录（所有图标、图片、字体等）
ASSETS_DIR: str = os.path.join(PROJECT_ROOT, "assets")
ICONS_DIR: str = os.path.join(ASSETS_DIR, "icons")         # 图标子目录
IMAGES_DIR: str = os.path.join(ASSETS_DIR, "images")       # 封面/背景图片子目录

# 歌词文件目录（.lrc 文件统一存放处）
LYRICS_DIR: str = os.path.join(PROJECT_ROOT, "lyrics")

# 音乐文件目录（.mp3 / .flac / .wav 等音频文件）
MUSIC_DIR: str = os.path.join(PROJECT_ROOT, "music")

# 日志目录（可选，用于调试记录）
LOGS_DIR: str = os.path.join(PROJECT_ROOT, "logs")


def get_path(*sub_paths: str) -> str:
    """
    便捷工具函数：基于项目根目录拼接子路径。

    用法示例：
        get_path("music", "song.mp3")   →  "<PROJECT_ROOT>/music/song.mp3"
        get_path("assets", "icons")     →  "<PROJECT_ROOT>/assets/icons"
    """
    return os.path.join(PROJECT_ROOT, *sub_paths)


# ============================================================================
#  二、UI 视觉常量 — 酷我经典风格
# ============================================================================

class COLORS:
    """
    粉白少女风配色体系（甜美可爱 UI 风格）。

    使用方式：COLORS.PRIMARY_PINK  或  COLORS.BG_MAIN
    """
    # ---------- 主题粉色系 ----------
    PRIMARY_PINK: str       = "#FF6B9D"   # 主色调（暖玫红，按钮、高亮）
    PRIMARY_PINK_DARK: str  = "#E5507D"   # 深玫红（悬停/按下态）
    PRIMARY_PINK_LIGHT: str = "#FFB3C6"   # 浅粉（次要高亮/装饰）

    # 兼容旧代码的别名
    PRIMARY_GREEN: str       = PRIMARY_PINK
    PRIMARY_GREEN_DARK: str  = PRIMARY_PINK_DARK
    PRIMARY_GREEN_LIGHT: str = PRIMARY_PINK_LIGHT

    # ---------- 背景色系（粉白）----------
    BG_DARK: str       = "#FFF0F3"         # 主背景色（浅粉底）
    BG_MEDIUM: str     = "#FFFFFF"         # 中等背景（面板、卡片 - 纯白）
    BG_LIGHT: str      = "#FFE4EC"         # 浅背景（分隔线、交替行 - 淡粉）

    # ---------- 前景 / 文字色系 ----------
    TEXT_PRIMARY: str   = "#5D3A4A"         # 主文字（深紫褐）
    TEXT_SECONDARY: str = "#B8909E"         # 次要文字（灰粉）
    TEXT_HIGHLIGHT: str = PRIMARY_PINK      # 高亮文字（复用主粉）

    # ---------- 播放进度条 ----------
    PROGRESS_BG: str     = "#FFE4EC"       # 进度条底色（淡粉）
    PROGRESS_FG: str     = PRIMARY_PINK    # 进度条已播放部分（玫红）

    # ---------- 按钮 ----------
    BTN_HOVER: str       = "#FFF0F3"       # 按钮悬停背景


class FONTS:
    """
    统一字体规范。Windows 上默认使用微软雅黑，macOS/Linux 回退到系统默认。

    使用方式：FONTS.DEFAULT_FAMILY  或  FONTS.get_font(size, bold)
    """
    DEFAULT_FAMILY: str = "Microsoft YaHei"

    @staticmethod
    def get_font(size: int = 14, bold: bool = False) -> str:
        """生成可直接用于 QSS（Qt Style Sheet）的 font 属性字符串。"""
        weight = "bold" if bold else "normal"
        return f"font: {weight} {size}px '{FONTS.DEFAULT_FAMILY}';"


# 主窗口默认尺寸
class WINDOW_SIZE:
    """主窗口推荐尺寸，其他组员设计子面板时可参考此值做自适应。"""
    WIDTH: int  = 1500
    HEIGHT: int = 1000
    MIN_WIDTH: int  = 960
    MIN_HEIGHT: int = 600


# ============================================================================
#  三、播放模式枚举
# ============================================================================

@unique
class PLAY_MODE(Enum):
    """
    播放模式枚举，player_core 和 UI 控制栏通过此枚举通信。

    - SEQUENTIAL : 顺序播放 —— 当前歌单播完后自动切下一首，播完最后一首停止。
    - SINGLE_LOOP: 单曲循环 —— 始终重复当前歌曲。
    - RANDOM     : 随机播放 —— 从当前歌单中随机选取下一首。
    """
    SEQUENTIAL  = "sequential"
    SINGLE_LOOP = "single_loop"
    RANDOM      = "random"


# ============================================================================
#  四、歌曲数据字典标准规范（注释性文档）
# ============================================================================
"""
全组统一的歌曲数据字典字段说明（非代码，仅为规范文档）。

每一首歌曲在系统中以 Python dict 表示，所有模块（1号~6号）必须严格遵守此结构：

    {
        "id":        int,      # 歌曲唯一标识符（可用数据库自增 ID 或 hash）
        "title":     str,      # 歌曲标题  （如 "晴天"）
        "artist":    str,      # 歌手名称  （如 "周杰伦"）
        "album":     str,      # 所属专辑  （如 "叶惠美"）
        "duration":  int,      # 总时长（秒），mp3 文件元数据读取或手动录入
        "file_path": str,      # 音频文件绝对路径（如 MUSIC_DIR/晴天.mp3）
        "lrc_path":  str,      # 歌词文件绝对路径（如 LYRICS_DIR/晴天.lrc），无歌词则为 ""
        "cover_path": str,     # 封面图绝对路径（如 IMAGES_DIR/晴天.jpg），无封面则为 ""
    }

示例：
    song = {
        "id": 1,
        "title": "晴天",
        "artist": "周杰伦",
        "album": "叶惠美",
        "duration": 269,
        "file_path": "E:/project/music/晴天.mp3",
        "lrc_path": "E:/project/lyrics/晴天.lrc",
        "cover_path": "E:/project/assets/images/晴天.jpg",
    }
"""


# ============================================================================
#  五、播放器内部常量
# ============================================================================

# 进度轮询间隔（毫秒）—— player_core 每隔此时间发射一次 position_changed 信号
POSITION_POLL_INTERVAL_MS: int = 100

# 音量映射范围
VOLUME_MIN: float = 0.0    # 音频库静音
VOLUME_MAX: float = 1.0    # 音频库最大音量

# 支持的音频文件扩展名
SUPPORTED_AUDIO_EXTENSIONS: tuple = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac")
