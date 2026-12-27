"""合并时间段，调用 FFmpeg 剪辑"""
import subprocess

from template_library import rule_for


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