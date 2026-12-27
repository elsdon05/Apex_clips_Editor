import shutil
import subprocess
from pathlib import Path

import cv2

BASE = Path(__file__).parent
VIDEO_DIR = BASE / "test_videos"   # 要处理的录屏文件夹
CLIP_DIR = BASE / "clips"          # 剪出来的片段
THRESHOLD = 0.8
INTERVAL = 0.5
LANGUAGE = "auto"   # 游戏语言: "ja" 日语, "en" 英语, "cns" 中文, "auto" 全部都比

# 每种提示各自的时间：(出现前保留几秒, 出现后保留几秒)
# 按模板文件名的开头来区分，例如 assist_ja.png 属于 assist
RULES = {
    "assist": (10, 10),
    "knockdown": (20, 30),
    "elimination": (20, 10),
    "eliminate": (20, 10),     # 旧文件名也认
    "squad_wipe": (30, 60),
}
DEFAULT_RULE = (20, 20)        # 文件名不属于以上任何一种时



def fmt(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}m{s:02d}s"


def rule_for(name):
    for prefix, rule in RULES.items():
        if name.lower().startswith(prefix):
            return rule
    return DEFAULT_RULE


def load_templates():
    """按 LANGUAGE 读取 templates 里的 png"""
    templates = {}
    for path in sorted((BASE / "templates").glob("*.png")):
        if LANGUAGE != "auto" and not path.stem.lower().endswith(f"_{LANGUAGE}"):
            continue
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if image is None:
            print(f"读不到，跳过: {path.name}（文件名请只用英文和数字）")
            continue
        if rule_for(path.stem) == DEFAULT_RULE:
            print(f"注意: {path.name} 认不出种类，按前后各 20 秒处理")
        templates[path.stem] = image
    if not templates:
        raise SystemExit(f"templates 里没有 LANGUAGE = {LANGUAGE} 的可用 png")
    print(f"语言: {LANGUAGE}，使用模板: {', '.join(templates)}")
    return templates


def detect(video, templates):
    """返回识别结果 [(时间点, 模板名), ...] 和视频总长度"""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps:
        print(f"打不开，跳过: {video.name}")
        return [], 0
    step = max(1, round(fps * INTERVAL))
    hits = []
    last_seen = {}
    best = {name: 0.0 for name in templates}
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
                best[name] = max(best[name], score)
                if score >= THRESHOLD:
                    if t - last_seen.get(name, -10) > 3:
                        print(f"  {fmt(t)}  {name}  {score:.2f}", flush=True)
                    last_seen[name] = t
                    hits.append((t, name))
        frame_no += 1

    cap.release()
    print("  最高相似度:", {n: round(float(s), 2) for n, s in best.items()})
    return hits, frame_no / fps


def merge(hits, duration):
    """按各自的种类向前后扩展，重叠的合并成一段"""
    ranges = []
    for t, name in hits:
        before, after = rule_for(name)
        ranges.append((max(0, t - before), min(duration, t + after)))
    segments = []
    for start, end in sorted(ranges):
        if segments and start <= segments[-1][1]:
            segments[-1][1] = max(segments[-1][1], end)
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