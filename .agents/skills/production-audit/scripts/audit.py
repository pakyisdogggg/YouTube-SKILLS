"""Audit the delivered video with ffprobe and a full decode. Writes JSON to stdout."""
import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path
import subprocess


def inspect(path, size=None, fps=None, duration=None, audio="any"):
    file = str(Path(path).resolve(strict=True))
    def probe(*args):
        return json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", *args, "-of", "json", file]))
    video = probe("-select_streams", "V:0", "-show_entries",
                  "stream=codec_name,width,height,avg_frame_rate,duration,nb_frames")["streams"][0]
    tracks = probe("-select_streams", "a", "-show_entries",
                   "stream=codec_name,duration,sample_rate,channels").get("streams", [])
    rate = Fraction(video["avg_frame_rate"])
    problems = []
    if size and size != f"{video['width']}x{video['height']}":
        problems.append("size")
    if fps and abs(rate-Fraction(fps)) > Fraction(1, 1000):
        problems.append("fps")
    if duration is not None:
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("Expected a positive duration")
        if "duration" not in video:
            problems.append("unknown video duration")
        elif abs(float(video["duration"])-duration) > 1/float(rate)+1e-6:
            problems.append("duration")
    if (audio == "required" and not tracks) or (audio == "absent" and tracks):
        problems.append("audio")
    run = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-abort_on",
                          "empty_output_stream", "-i", file, "-map", "0:V:0", "-map", "0:a?",
                          "-f", "null", "-"], capture_output=True, text=True)
    if run.returncode or run.stderr.strip():
        problems.append("decode")
    digest = hashlib.sha256()
    with open(file, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            digest.update(chunk)
    return dict(file=Path(file).name, sha256=digest.hexdigest(), video=video, audio=tracks,
                decoded="decode" not in problems, errors=problems, log=run.stderr[-500:],
                unchecked=["visual quality", "listening", "data accuracy", "plugin usage"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path")
    p.add_argument("--size")
    p.add_argument("--fps")
    p.add_argument("--duration", type=float)
    p.add_argument("--audio", choices=["any", "required", "absent"], default="any")
    try:
        report = inspect(**vars(p.parse_args()))
    except (OSError, ValueError, ZeroDivisionError, KeyError, IndexError, subprocess.SubprocessError) as err:
        report = {"errors": [str(err) or "No usable video stream"]}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(int(bool(report["errors"])))
