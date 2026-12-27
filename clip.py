"""主程序：把各个部分串起来"""
import shutil

import settings
from cutter import cut, merge
from detector import detect, fmt
from settings import BASE, CLIP_DIR     # watch.py 和测试脚本会用到
from template_library import load_templates


def main():
    if not shutil.which("ffmpeg"):
        raise SystemExit("找不到 ffmpeg，请先安装，再重新打开 VS Code")
    templates = load_templates()
    videos = sorted(p for p in settings.VIDEO_DIR.glob("*")
                    if p.suffix.lower() in (".mp4", ".mkv"))
    if not videos:
        raise SystemExit(f"没有找到视频: {settings.VIDEO_DIR}")
    settings.CLIP_DIR.mkdir(exist_ok=True)

    for video in videos:
        print(f"扫描中: {video.name}")
        hits, duration = detect(video, templates)
        segments = merge(hits, duration)
        for i, (start, end) in enumerate(segments, 1):
            output = settings.CLIP_DIR / f"{video.stem}_{i:02d}_{fmt(start)}{video.suffix}"
            cut(video, start, end, output)
            print(f"已剪出: {output.name}（{end - start:.0f} 秒）")
        print(f"{video.name} 完成，共 {len(segments)} 段")


if __name__ == "__main__":
    main()