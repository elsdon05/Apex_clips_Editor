import time
from pathlib import Path

from clip import CLIP_DIR, cut, detect, fmt, load_templates, merge

WATCH_DIR = Path(r"D:\OBS recording")   # OBS 保存录屏的文件夹
STABLE_SECONDS = 30   # 文件大小这么久没变化，就认为录制结束


def list_videos():
    # 只看这一层，不进子文件夹
    return [p for p in WATCH_DIR.glob("*") if p.suffix.lower() in (".mp4", ".mkv")]


def process(video, templates):
    print(f"扫描中: {video.name}")
    hits, duration = detect(video, templates)
    segments = merge(hits, duration)
    for i, (start, end) in enumerate(segments, 1):
        output = CLIP_DIR / f"{video.stem}_{i:02d}_{fmt(start)}{video.suffix}"
        cut(video, start, end, output)
        print(f"已剪出: {output.name}")
    print(f"{video.name} 完成，共 {len(segments)} 段")


def main():
    if not WATCH_DIR.is_dir():
        raise SystemExit(f"找不到文件夹: {WATCH_DIR}")
    templates = load_templates()
    CLIP_DIR.mkdir(exist_ok=True)
    done = {p.stem for p in list_videos()}   # 启动前就有的视频不处理
    waiting = {}                             # 文件 -> (大小, 上次变化时间)
    print(f"监控中: {WATCH_DIR}（按 Ctrl+C 停止）")

    while True:
        for video in list_videos():
            if video.stem in done:
                continue
            try:
                size = video.stat().st_size
            except OSError:
                continue
            old = waiting.get(video)
            if old is None or old[0] != size:
                waiting[video] = (size, time.time())
            elif size > 0 and time.time() - old[1] >= STABLE_SECONDS:
                done.add(video.stem)   # 同名的 mkv / mp4 只处理一次
                try:
                    process(video, templates)
                except Exception as error:
                    print(f"处理失败 {video.name}: {error}")
        time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("已停止监控")