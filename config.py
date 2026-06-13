"""
===============================================================================
  全局配置文件  config.py  —  樱韵乐盒音乐播放器
  ===============================================================================
  职责：
    1. 为全组提供统一的项目路径常量，所有文件读写都基于此文件。
    2. 定义 UI 视觉常量（配色、字体、窗口尺寸），保证界面风格统一。
    3. 定义播放模式枚举，供 player_core 和 UI 模块共同引用。
    4. 定义歌曲数据字典的字段规范（全组约定）。

  使用方式（其他组员）：
    from config import COLORS, FONTS, WINDOW_SIZE, PLAY_MODE, get_path

  ⚠️ 注意：
    - 所有路径基于 PROJECT_ROOT 动态计算，禁止硬编码绝对路径。
    - PyInstaller 打包后 sys.frozen=True，PROJECT_ROOT 指向 exe 所在目录。

  作者：1号 — 张涵博（总架构师）
===============================================================================
"""

# ---------- 标准库导入 ----------
import os               # 文件路径拼接、目录扫描、文件存在性检查
import sys              # 判断是否 PyInstaller 打包运行（sys.frozen）
from enum import Enum, unique  # 枚举类型（保证播放模式值唯一）


# ============================================================================
#  一、项目路径常量
# ============================================================================
# 说明：所有路径都基于"项目根目录"动态计算，不硬编码绝对路径，
#       确保项目拷贝到任意机器上都能正常运行。
#       兼容 PyInstaller 打包：打包后 sys.executable 指向 exe 所在目录。

def _get_project_root() -> str:
    """获取项目根目录，兼容 PyInstaller 打包。
    sys.frozen 为 True → 打包后的 exe 运行环境，根目录 = exe 所在目录。
    sys.frozen 为 False → 普通 Python 解释器运行，根目录 = 本文件所在目录。
    """
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后运行：所有资源相对于 exe 所在文件夹
        return os.path.dirname(sys.executable)
    else:
        # 正常 Python 解释器运行：相对于 config.py 所在目录
        return os.path.dirname(os.path.abspath(__file__))

PROJECT_ROOT: str = _get_project_root()          # 项目根目录（绝对路径）

# 资源根目录（所有图标、图片、字体等静态资源 ）
ASSETS_DIR: str = os.path.join(PROJECT_ROOT, "assets")     # 静态资源根目录
ICONS_DIR: str = os.path.join(ASSETS_DIR, "icons")         # 图标子目录（.png/.svg）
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

    参数：
        *sub_paths: 可变数量的子路径字符串，按传入顺序拼接。

    返回：
        str: 拼接后的完整绝对路径。
    """
    return os.path.join(PROJECT_ROOT, *sub_paths)


# ============================================================================
#  二、UI 视觉常量 — 粉白少女风
# ============================================================================

class COLORS:
    """
    粉白少女风配色体系（甜美可爱 UI 风格）。

    所有颜色以十六进制字符串定义，各模块通过 COLORS.XXX 引用。
    如需切换主题，只需修改本类的色值即可全局生效。
    """
    # ---------- 主题粉色系 ----------
    PRIMARY_PINK: str       = "#FF6B9D"   # 主色调（暖玫红，用于按钮、高亮、进度条）
    PRIMARY_PINK_DARK: str  = "#E5507D"   # 深玫红（按钮悬停/按下态）
    PRIMARY_PINK_LIGHT: str = "#FFB3C6"   # 浅粉（次要高亮、选中行背景、装饰边框）

    # 兼容旧代码的别名（供其他模块引用，指向粉色系）
    PRIMARY_GREEN: str       = PRIMARY_PINK       # 主色调别名
    PRIMARY_GREEN_DARK: str  = PRIMARY_PINK_DARK  # 深色调别名
    PRIMARY_GREEN_LIGHT: str = PRIMARY_PINK_LIGHT # 浅色调别名

    # ---------- 背景色系（粉白底）----------
    BG_DARK: str       = "#FFF0F3"         # 主背景色（浅粉底色，最外层窗口背景）
    BG_MEDIUM: str     = "#FFFFFF"         # 中等背景（纯白面板、卡片、表格）
    BG_LIGHT: str      = "#FFE4EC"         # 浅背景（淡粉，用于分隔线、表格交替行）

    # ---------- 前景 / 文字色系 ----------
    TEXT_PRIMARY: str   = "#5D3A4A"         # 主文字色（深紫褐，保证白色背景下可读）
    TEXT_SECONDARY: str = "#B8909E"         # 次要文字色（灰粉，副标题、提示）
    TEXT_HIGHLIGHT: str = PRIMARY_PINK      # 高亮文字色（复用主粉色，强调文字）

    # ---------- 播放进度条 ----------
    PROGRESS_BG: str     = "#FFE4EC"       # 进度条底色（淡粉，未播放部分）
    PROGRESS_FG: str     = PRIMARY_PINK    # 进度条前景色（玫红，已播放部分）

    # ---------- 按钮 ----------
    BTN_HOVER: str       = "#FFF0F3"       # 按钮悬停背景色（浅粉高亮）


class FONTS:
    """
    统一字体规范。Windows 上默认使用微软雅黑，macOS/Linux 回退到系统默认。

    提供静态方法 get_font() 生成 QSS 格式的 font 属性字符串，
    避免各模块手动拼接 CSS 字体字符串。
    """
    DEFAULT_FAMILY: str = "Microsoft YaHei"  # 默认字体族（Windows 标准中文字体）

    @staticmethod
    def get_font(size: int = 14, bold: bool = False) -> str:
        """
        生成可直接用于 QSS（Qt Style Sheet）的 font 属性字符串。

        参数：
            size: 字号（px），默认 14。
            bold: 是否加粗，默认 False。

        返回：
            str: 例如 "font: normal 14px 'Microsoft YaHei';"
        """
        weight = "bold" if bold else "normal"  # 粗体 / 正常字重
        return f"font: {weight} {size}px '{FONTS.DEFAULT_FAMILY}';"


# 主窗口默认尺寸
class WINDOW_SIZE:
    """主窗口推荐尺寸，其他组员设计子面板时可参考此值做自适应。"""
    WIDTH: int  = 1200    # 默认窗口宽度（px），比常见的 1000 更大，显示内容更多
    HEIGHT: int = 780     # 默认窗口高度（px）
    MIN_WIDTH: int  = 960  # 最小宽度（防止布局挤压变形，低于此值布局会错乱）
    MIN_HEIGHT: int = 600  # 最小高度


# ============================================================================
#  三、播放模式枚举
# ============================================================================

@unique  # 装饰器确保枚举值不重复
class PLAY_MODE(Enum):
    """
    播放模式枚举，player_core 和 UI 控制栏通过此枚举通信。

    每个模式有唯一的字符串值，可序列化/日志打印。

    - SEQUENTIAL : 顺序播放 —— 当前歌单播完后自动切下一首，播完最后一首停止。
    - SINGLE_LOOP: 单曲循环 —— 始终重复当前歌曲。
    - RANDOM     : 随机播放 —— 从当前歌单中随机选取下一首。
    """
    SEQUENTIAL  = "sequential"   # 顺序播放
    SINGLE_LOOP = "single_loop"  # 单曲循环
    RANDOM      = "random"       # 随机播放


# ============================================================================
#  四、歌曲数据字典标准规范（注释性文档）
# ============================================================================
"""
全组统一的歌曲数据字典字段说明（非代码，仅为规范文档）。

每一首歌曲在系统中以 Python dict 表示，所有模块必须严格遵守此结构：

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
# 100ms = 每秒 10 次刷新，兼顾进度条流畅度与 CPU 占用
POSITION_POLL_INTERVAL_MS: int = 100

# 音量映射范围（pygame.mixer 接受的浮点范围）
VOLUME_MIN: float = 0.0    # 音频库静音（对应 UI 音量 0）
VOLUME_MAX: float = 1.0    # 音频库最大音量（对应 UI 音量 100）

# 支持的音频文件扩展名（校验时使用）
SUPPORTED_AUDIO_EXTENSIONS: tuple = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac")
