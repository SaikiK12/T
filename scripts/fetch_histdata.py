"""Free one-minute bid quotes from HistData.com (currencies, metals, twelve indices; New York clock to 2018, then a server's clock on European summer time: see `local` in run_noise_area.py; no volume), through
the site's own download form, one file at a time with a pause. A full year comes as one zip, the current year as one zip a month.

usage: python scripts/fetch_histdata.py FOLDER SPXUSD 2023 2024 2025 2026/1 2026/2
"""
import re
import subprocess
import sys
import time
from pathlib import Path

BASE = "https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/"


def main():
    folder, pair, periods = Path(sys.argv[1]), sys.argv[2].upper(), sys.argv[3:]
    folder.mkdir(parents=True, exist_ok=True)
    jar = folder / f".cookies_{pair}"
    for p in periods:
        out = folder / f"{pair}_{p.replace('/', '')}.zip"
        if out.exists() and out.stat().st_size > 10000:
            continue
        page = BASE + f"{pair.lower()}/{p}"
        html = subprocess.run(["curl", "-sS", "-L", "-m", "40", "-c", str(jar), page], capture_output=True, text=True).stdout
        form = dict(re.findall(r'name="(tk|date|datemonth|platform|timeframe|fxpair)" id="\w+" value="([^"]*)"', html))
        if len(form) < 6:
            print(p, "no form")
            continue
        cmd = ["curl", "-sS", "-L", "-m", "90", "-b", str(jar), "-e", page, "-o", str(out), "-w", "%{http_code} %{size_download}"]
        for k, v in form.items():
            cmd += ["--data-urlencode", f"{k}={v}"]
        print(p, subprocess.run(cmd + ["https://www.histdata.com/get.php"], capture_output=True, text=True).stdout, flush=True)
        time.sleep(2)
    jar.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
