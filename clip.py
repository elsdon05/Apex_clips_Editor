import shutil
import subprocess
from pathlib import Path

import cv2

BASE = Path(__file__).parent
VIDEO_DIR = BASE / "test_videos"   # 要处理的录屏文件夹
CLIP_DIR = BASE / "clips"          # 剪出来的片段
THRESHOLD = 0.8
INTERVAL = 0.5
BEFORE = 20   # 提示出现前保留多少秒
AFTER = 60    # 提示出现后保留多少秒


def fmt(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}m{s:02d}s"


def load_templates():
    templates = {}
    for name in ("knockdown", "squad_wipe"):
        path = BASE / "templates" / f"{name}.png"
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise SystemExit(f"读不到模板图: {path}")
        templates[name] = image
    return templates


def detect(video, templates):
    """返回所有识别到提示的时间点（秒）和视频总长度"""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps:
        print(f"打不开，跳过: {video.name}")
        return [], 0
    step = max(1, round(fps * INTERVAL))
    hits = []
    frame_no = 0

    while cap.grab():
        if frame_no % step == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            h, w = frame.shape[:2]
            area = frame[int(h * 0.65):int(h * 0.92), int(w * 0.2):int(w * 0.8)]
            gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)
            t = frame_no / fps
            for name, template in templates.items():
                result = cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)
                score = cv2.minMaxLoc(result)[1]
                if score >= THRESHOLD:
                    if not hits or t - hits[-1] > 3:
                        print(f"  {fmt(t)}  {name}  {score:.2f}", flush=True)
                    hits.append(t)
                    break
        frame_no += 1

    cap.release()
    return hits, frame_no / fps


def merge(hits, duration):
    """每个时间点前后扩展，重叠的合并成一段"""
    segments = []
    for t in hits:
        start = max(0, t - BEFORE)
        end = min(duration, t + AFTER)
        if segments and start <= segments[-1][1]:
            segments[-1][1] = end
        else:
            segments.append([start, end])
    return segments


def cut(video, start, end, output):
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{start:.2f}", "-i", str(video), "-t", f"{end - start:.2f}",
        "-map", "0", "-c", "copy",          # 保留所有音轨，不重新编码
        "-avoid_negative_ts", "make_zero",
        str(output),
    ], check=True)


def main():
    if not shutil.which("ffmpeg"):
        raise SystemExit("找不到 ffmpeg，请先安装，再重新打开 VS Code")
    templates = load_templates()
    videos = sorted(p for p in VIDEO_DIR.glob("*")
                    if p.suffix.lower() in (".mp4", ".mkv"))
    if not videos:
        raise SystemExit(f"没有找到视频: {VIDEO_DIR}")
    CLIP_DIR.mkdir(exist_ok=True)

    for video in videos:
        print(f"扫描中: {video.name}")
        hits, duration = detect(video, templates)
        segments = merge(hits, duration)
        for i, (start, end) in enumerate(segments, 1):
            output = CLIP_DIR / f"{video.stem}_{i:02d}_{fmt(start)}{video.suffix}"
            cut(video, start, end, output)
            print(f"已剪出: {output.name}（{end - start:.0f} 秒）")
        print(f"{video.name} 完成，共 {len(segments)} 段")


if __name__ == "__main__":
    main()