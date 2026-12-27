"""扫描视频，找出提示出现的时间点"""
import cv2

import settings


def fmt(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}m{s:02d}s"


def detect(video, templates):
    """返回识别结果 [(时间点, 模板名), ...] 和视频总长度"""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps:
        print(f"打不开，跳过: {video.name}")
        return [], 0
    step = max(1, round(fps * settings.INTERVAL))
    hits = []
    last_seen = {}
    best = {name: 0.0 for name, _ in templates.items()}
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
                if score >= settings.THRESHOLD:
                    if t - last_seen.get(name, -10) > 3:
                        print(f"  {fmt(t)}  {name}  {score:.2f}", flush=True)
                    last_seen[name] = t
                    hits.append((t, name))
        frame_no += 1

    cap.release()
    print("  最高相似度:", {n: round(float(s), 2) for n, s in best.items()})
    return hits, frame_no / fps