"""所有可以改的设置都在这里"""
from pathlib import Path

BASE = Path(__file__).parent
VIDEO_DIR = BASE / "test_videos"   # 要处理的录屏文件夹
CLIP_DIR = BASE / "clips"          # 剪出来的片段
TEMPLATE_DIR = BASE / "templates"

LANGUAGE = "ja"    # "ja" 日语, "en" 英语, "cns" 中文, "auto" 全部都比
THRESHOLD = 0.8    # 相似度超过它才算识别到
INTERVAL = 0.5     # 每隔多少秒检查一帧

# 每种提示的时间：(出现前保留几秒, 出现后保留几秒)
RULES = {
    "assist": (10, 10),
    "knockdown": (20, 30),
    "elimination": (20, 10),
    "eliminate": (20, 10),     # 旧文件名也认
    "squad_wipe": (30, 60),
}
DEFAULT_RULE = (20, 20)        # 认不出种类时