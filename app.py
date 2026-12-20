import os
import shutil
import tempfile
from urllib.parse import urlparse

import yt_dlp
from flask import Flask, jsonify, render_template, request, send_file, after_this_request

app = Flask(__name__)

QUALITIES = [720, 1080, 2160]
BLOCKED = ("youtube.com", "youtu.be", "youtube-nocookie.com")


def fmt_selector(h):
    return f"bv*[height<={h}]+ba/b[height<={h}]"


def validate(url):
    p = urlparse(url or "")
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Ungueltige URL")
    host = p.hostname.lower()
    if any(host == b or host.endswith("." + b) for b in BLOCKED):
        raise ValueError("YouTube wird nicht unterstuetzt")
    return url


def size_of(f, duration):
    s = f.get("filesize") or f.get("filesize_approx")
    if s:
        return s
    tbr = f.get("tbr")
    if tbr and duration:
        return int(tbr * 125 * duration)
    return None


def base_opts():
    return {"quiet": True, "no_warnings": True, "noplaylist": True,
            "format_sort": ["res", "ext:mp4:m4a"]}


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/info")
def info():
    try:
        url = validate((request.get_json(silent=True) or {}).get("url"))
        with yt_dlp.YoutubeDL(base_opts()) as ydl:
            data = ydl.extract_info(url, download=False)
            duration = data.get("duration")
            formats = data.get("formats") or []
            out = []
            for h in QUALITIES:
                sel = ydl.build_format_selector(fmt_selector(h))
                ctx = {"formats": formats, "incomplete_formats": False}
                try:
                    chosen = next(iter(sel(ctx)), None)
                except Exception:
                    chosen = None
                if not chosen:
                    out.append({"height": h, "available": False})
                    continue
                parts = chosen.get("requested_formats") or [chosen]
                sizes = [size_of(p, duration) for p in parts]
                total = sum(sizes) if all(sizes) else None
                real_h = max((p.get("height") or 0) for p in parts)
                out.append({"height": h, "available": True, "actual_height": real_h,
                            "size": total,
                            "estimated": any(not (p.get("filesize")) for p in parts)})
            # Duplikate (gleiche echte Aufloesung) als nicht verfuegbar markieren
            seen = set()
            for o in out:
                if o.get("available"):
                    if o["actual_height"] in seen:
                        o["available"] = False
                    seen.add(o["actual_height"])
        return jsonify(title=data.get("title"), thumbnail=data.get("thumbnail"),
                       duration=duration, qualities=out)
    except Exception as e:
        return jsonify(error=str(e)), 400


@app.get("/api/download")
def download():
    try:
        url = validate(request.args.get("url"))
        h = int(request.args.get("height", 0))
        if h not in QUALITIES:
            raise ValueError("Ungueltige Qualitaet")
    except Exception as e:
        return jsonify(error=str(e)), 400

    tmp = tempfile.mkdtemp(prefix="ytdlp_")
    opts = base_opts() | {
        "format": fmt_selector(h),
        "merge_output_format": "mp4",
        "outtmpl": os.path.join(tmp, "%(title).150B.%(ext)s"),
        "restrictfilenames": True,
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)
        files = [f for f in os.listdir(tmp) if f.endswith(".mp4")] or os.listdir(tmp)
        path = os.path.join(tmp, files[0])
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return jsonify(error=str(e)), 400

    @after_this_request
    def cleanup(resp):
        resp.call_on_close(lambda: shutil.rmtree(tmp, ignore_errors=True))
        return resp

    return send_file(path, as_attachment=True, download_name=os.path.basename(path))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
