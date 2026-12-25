from pathlib import Path

import cv2

BASE = Path(__file__).parent
THRESHOLD = 0.8   # 相似度超过它才算识别到
INTERVAL = 0.5    # 每隔多少秒检查一帧


def fmt(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def main():
    templates = {}
    for name in ("knockdown", "squad_wipe"):
        path = BASE / "templates" / f"{name}.png"
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise SystemExit(f"读不到模板图: {path}")
        templates[name] = image

    videos = [p for p in (BASE / "test_videos").glob("test.*")
              if p.suffix.lower() in (".mp4", ".mkv")]
    if not videos:
        raise SystemExit("test_videos 里没有 test.mp4 或 test.mkv")

    cap = cv2.VideoCapture(str(videos[0]))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps:
        raise SystemExit("打不开视频")
    step = max(1, round(fps * INTERVAL))

    best = {name: 0.0 for name in templates}
    last_seen = {}
    frame_no = 0

    while cap.grab():
        if frame_no % step == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            h, w = frame.shape[:2]
            # 只看屏幕中下方
            area = frame[int(h * 0.65):int(h * 0.92), int(w * 0.2):int(w * 0.8)]
            gray = cv2.cvtColor(area, cv2.COLOR_BGR2GRAY)
            t = frame_no / fps

            for name, template in templates.items():
                result = cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED)
                score = cv2.minMaxLoc(result)[1]
                best[name] = max(best[name], score)
                if score >= THRESHOLD:
                    # 提示会停留几秒，连续出现只记一次
                    if t - last_seen.get(name, -10) > 3:
                        print(f"{fmt(t)}  {name}  相似度 {score:.2f}", flush=True)
                    last_seen[name] = t
        frame_no += 1

    cap.release()
    print("扫描完成。最高相似度:",
          {name: round(float(score), 2) for name, score in best.items()})


if __name__ == "__main__":
    main()