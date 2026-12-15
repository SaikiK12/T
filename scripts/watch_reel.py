"""Watch a reel or short video the owner sends: the video, its speech and its frames, not only its caption.

The owner, 2026-12-08: "quand je t'envoie un reel insta tu le regardes plus ? … t'es obligé de le faire, prends les
tools nécessaires". The method is the lab's own from 2026-10-19 (`docs/REELS_TRANSCRIPT.md`): yt-dlp with no login,
faster-whisper on CPU for the speech, ffmpeg for the frames. A login wall on the page is not a wall on the media.

For each URL it writes, under OUT/<id>/:
- reel.mp4 and reel.info.json (yt-dlp);
- frames/f_NNN.jpg, one a second, and sheet.jpg, one frame every four seconds on one image, to look at;
- transcript.txt, timestamped segments with the detected language;
- summary.md: account, date, duration, caption and transcript, ready to quote.

OUT must be outside the repository (media are never committed). faster-whisper is not in the lab's .venv: by default
a tool environment is created once under OUT/.whisper_env (`--whisper-python` names another interpreter).

usage: python scripts/watch_reel.py URL [URL ...] --out SCRATCH_DIR [--model small] [--whisper-python PATH]

When yt-dlp gets HTTP 429 (Instagram's rate limit), the media can still be reached without a login. Open the reel in
the patchright browser, list `performance.getEntriesByType('resource')` for `.mp4` URLs, and drop their
`bytestart` and `byteend` parameters: the m367 entries are the video qualities and the m78 entry is the audio.
Fetch the best video and the audio with curl, join them with `ffmpeg -i video.mp4 -i audio.mp4 -c copy reel.mp4`, and
transcribe as TRANSCRIBE does (an array, never a path: the tool env's PyAV rejects faster-whisper's path call).
Reel 26 of `docs/REELS_TRANSCRIPT.md` was watched this way on 2026-12-15.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import venv

REPO = pathlib.Path(__file__).resolve().parents[1]

TRANSCRIBE = r'''
import subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
path, model_name = sys.argv[1], sys.argv[2]
raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1",
                      "-ar", "16000", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(raw, np.float32)
segs, info = WhisperModel(model_name, device="cpu", compute_type="int8").transcribe(audio, beam_size=5)
print(f"language={info.language} p={info.language_probability:.2f}")
for s in segs:
    print(f"[{s.start:5.1f}-{s.end:5.1f}] {s.text.strip()}")
'''


def reel_id(url):
    """The post id of an Instagram, TikTok or YouTube Shorts link; else a safe slug of the URL."""
    m = re.search(r"instagram\.com/(?:reel|reels|p|tv)/([A-Za-z0-9_-]+)", url)
    if m:
        return m.group(1)
    m = re.search(r"tiktok\.com/.*/video/(\d+)", url) or re.search(r"youtube\.com/shorts/([A-Za-z0-9_-]+)", url)
    if m:
        return m.group(1)
    return re.sub(r"[^A-Za-z0-9_-]+", "_", url)[-60:].strip("_") or "video"


def outside_repo(out):
    """True when OUT is not inside the repository."""
    out = pathlib.Path(out).resolve()
    return out != REPO and REPO not in out.parents


def whisper_python(out, given):
    if given:
        return given
    env = pathlib.Path(out) / ".whisper_env"
    py = env / "bin" / "python"
    if not py.exists():
        venv.create(env, with_pip=True)
    ok = subprocess.run([str(py), "-c", "import faster_whisper"], capture_output=True).returncode == 0
    if not ok:
        subprocess.run([str(py), "-m", "pip", "install", "-q", "faster-whisper"], check=True)
    return str(py)


def watch(url, out, model, wpy):
    d = pathlib.Path(out) / reel_id(url)
    (d / "frames").mkdir(parents=True, exist_ok=True)
    if not (d / "reel.mp4").exists():
        subprocess.run(["yt-dlp", "--no-progress", "-q", "--write-info-json", "--merge-output-format", "mp4",
                        "-o", str(d / "reel.%(ext)s"), url], check=True)
    mp4 = d / "reel.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(mp4), "-vf", "fps=1,scale=540:-1",
                    str(d / "frames" / "f_%03d.jpg")], check=True)
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(mp4), "-vf",
                    "fps=1/4,scale=270:-1,tile=6x4", "-frames:v", "1", str(d / "sheet.jpg")], check=True)
    script = pathlib.Path(out) / ".transcribe.py"
    script.write_text(TRANSCRIBE)
    tr = subprocess.run([wpy, "-I", str(script), str(mp4), model], capture_output=True, text=True,
                        env={"HF_HOME": str(pathlib.Path(out) / ".hf"), "PATH": "/usr/local/bin:/usr/bin:/bin"})
    transcript = tr.stdout if tr.returncode == 0 else f"transcription failed: {tr.stderr.strip()[-400:]}"
    (d / "transcript.txt").write_text(transcript)
    info = json.loads((d / "reel.info.json").read_text()) if (d / "reel.info.json").exists() else {}
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                         capture_output=True, text=True).stdout.strip()
    lines = [f"# {url}", "",
             f"- account: {info.get('channel') or info.get('uploader_id')} ({info.get('uploader')})",
             f"- date: {info.get('upload_date')}; duration: {dur} s; likes {info.get('like_count')}, "
             f"comments {info.get('comment_count')}",
             f"- caption: {(info.get('description') or '').strip()}",
             f"- frames: {d / 'sheet.jpg'} (one every 4 s), {d / 'frames'} (one a second)",
             "", "## Speech", "", transcript]
    (d / "summary.md").write_text("\n".join(lines))
    return d / "summary.md"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--out", required=True, help="a scratch directory outside the repository")
    ap.add_argument("--model", default="small", help="faster-whisper model; 'small' is multilingual")
    ap.add_argument("--whisper-python", default=None)
    a = ap.parse_args(argv)
    if not outside_repo(a.out):
        sys.exit("--out must be outside the repository: media are never committed")
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    wpy = whisper_python(a.out, a.whisper_python)
    failed = 0
    for url in a.urls:
        try:
            print(watch(url, a.out, a.model, wpy))
        except subprocess.CalledProcessError as e:
            failed += 1
            print(f"FAILED {url}: {' '.join(map(str, e.cmd[:2]))} exited {e.returncode}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
