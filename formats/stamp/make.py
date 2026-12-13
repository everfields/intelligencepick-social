"""1 Billion Models, "Ask it again": renders one piece.

    C:\\dev\\social-pc\\venv\\Scripts\\python.exe make.py pieces\\<slug>\\piece.json <out folder>

The piece (one JSON) is all that changes. The look, the voices, the pacing and the end card live here and in scene.html.
Writes video.mp4, phone.mp4, sheet.jpg, piece.json, copy.json, sources.json and, last, DONE.json."""
import hashlib, json, re, shutil, subprocess, sys, time, wave
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
FFMPEG = r"C:\dev\bot-for-president\design\node_modules\ffmpeg-static\ffmpeg.exe"
SR = 24000
NARR, JUDGE = "af_heart", "bf_emma"                     # Kokoro-82M: the narrator (a woman, US) and the judge (a woman, British)
SPEED = {NARR: 1.14, JUDGE: 1.3}
AFFILIATE = "We may earn a commission when you buy through our site."      # also on the end card (scene.html)
GAP = {"n1": .30, "n2": .22, "n3": .30, "n4": .38, "n5": .30, "n6": .38, "n7": .28, "n8": 0}   # silence after each line


def speak(pipes, text, voice):
    """One line. '|' in the text marks a cue: the time, from the start of the clip, at which the next word begins."""
    plain, marks = "", []
    for ch in re.sub(r"\[([^\]]+)\]\(/[^)]*/\)", r"\1", text):
        if ch == "|": marks.append(len(plain))
        else: plain += ch
    from kokoro import KPipeline
    pipe = pipes.setdefault(voice[0], KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M", device="cpu"))
    parts, toks, phon, off = [], [], [], 0.0
    for r in pipe(text.replace("|", ""), voice=voice, speed=SPEED[voice]):
        a = np.asarray(r.audio, dtype=np.float32)
        for t in (r.tokens or []):
            toks.append((t.text + (t.whitespace or ""), None if t.start_ts is None else t.start_ts + off))
        off += len(a) / SR; parts.append(a); phon.append(r.phonemes)
    a = np.concatenate(parts)
    idx = np.where(np.abs(a) > 0.012)[0]
    lead = max(0, idx[0] - int(.03 * SR)); a = a[lead: idx[-1] + int(.03 * SR)]
    cues = []
    for m in marks:
        pos, when = 0, None
        for txt, ts in toks:
            if pos >= m and ts is not None: when = ts - lead / SR; break
            pos += len(txt)
        if when is None: when = m / max(1, len(plain)) * len(a) / SR
        cues.append(round(max(0.0, when), 3))
    v = a[np.abs(a) > 0.02 * np.max(np.abs(a))]         # the same loudness for every line, then a soft ceiling
    a = a / (np.sqrt(np.mean(v ** 2)) + 1e-9) * 0.135
    return np.tanh(a / 0.9) * 0.9, cues, " ".join(phon)


def thunk(seed):
    rng = np.random.default_rng(seed); n = int(0.22 * SR); t = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(95 * np.exp(-t * 14) + 48) / SR) * np.exp(-t * 22)
    click = rng.standard_normal(n) * np.exp(-t * 180) * 0.5
    return (body * 0.9 + np.convolve(click, np.ones(6) / 6, "same")) * 0.55


def ding():
    n = int(1.6 * SR); t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in [(1174.7, 1.0, 3.2), (2349.3, 0.35, 5.0), (3240.0, 0.18, 7.5), (587.3, 0.25, 2.6)])
    return s * np.minimum(1, t / 0.004) * 0.16


def whoosh(dur, seed):
    rng = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    k = np.hanning(48); k /= k.sum()
    return np.convolve(rng.standard_normal(n), k, "same") * np.sin(np.pi * t / dur) ** 2 * 0.22


def voice(piece, work):
    """The whole sound track and the timeline every picture move is tied to."""
    votes = piece["judge"]["votes"]
    key = hashlib.sha1(json.dumps([piece["say"], piece["claude"]["say"], piece["gpt"]["say"], votes, SPEED, GAP], sort_keys=True).encode()).hexdigest()
    tl_file = work / "timeline.json"
    if tl_file.exists() and (work / "audio.wav").exists():
        tl = json.loads(tl_file.read_text(encoding="utf-8"))
        if tl.get("voice_key") == key: return tl
    pipes, log = {}, []
    tl = {"voice_key": key, "lines": {}, "cues": {}, "stamps": []}
    track = np.zeros(int(60 * SR), dtype=np.float32)

    def put(a, at, gain=1.0):
        i = int(at * SR); track[i:i + len(a)] += a.astype(np.float32) * gain

    t = 0.35
    for name in ["n1", "n2", "n3", "n4", "n5", "j", "n6", "n7", "n8"]:
        if name == "j":                                 # the judge: one clip per name, repeated unchanged at every ask
            clip = {}
            for side in sorted(set(votes)):
                clip[side], _, ph = speak(pipes, piece[side]["say"], JUDGE); log.append(f"judge/{side} {len(clip[side]) / SR:.2f}s {ph}")
            longest = max(len(c) for c in clip.values()) / SR; step = max(0.70, longest + 0.06)
            for k, side in enumerate(votes):
                at = t + k * step; put(clip[side], at, 0.95); put(thunk(k), at - 0.02); tl["stamps"].append(round(at, 3))
            last = len(clip[votes[-1]]) / SR
            tl["lines"]["j"] = [round(t, 3), round(t + (len(votes) - 1) * step + last, 3)]
            t += (len(votes) - 1) * step + last + 0.42
            continue
        a, cues, ph = speak(pipes, piece["say"][name], NARR); log.append(f"{name} {len(a) / SR:.2f}s cues {cues} {ph}")
        put(a, t); tl["lines"][name] = [round(t, 3), round(t + len(a) / SR, 3)]; tl["cues"][name] = cues
        t += len(a) / SR + GAP[name]
    L = tl["lines"]
    put(whoosh(0.4, 2), L["n3"][0] - 0.25); put(whoosh(0.4, 3), L["n4"][0] - 0.25); put(whoosh(0.5, 4), L["n5"][0] - 0.25)
    put(ding(), L["n7"][0] - 0.05)
    tl["duration"] = round(t + 1.5, 3)
    track = np.clip(track[: int(tl["duration"] * SR)], -1, 1)
    up = np.interp(np.arange(len(track) * 2) / 2, np.arange(len(track)), track)      # 24 kHz to 48 kHz
    with wave.open(str(work / "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((up * 32767).astype("<i2").tobytes())
    (work / "voice.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    tl_file.write_text(json.dumps(tl, indent=1), encoding="utf-8")
    return tl


def intake(piece):
    """The publisher's rules, checked before anything is rendered."""
    c, bad = piece["copy"], []
    if len(c["youtube_title"]) > 70: bad.append(f"youtube_title is {len(c['youtube_title'])} characters (70 at most)")
    for k in ("youtube_title", "youtube_description", "tiktok_caption"):
        if "1billionmodels.com" not in c[k]: bad.append(f"{k} lacks 1billionmodels.com")
        if re.search(r"\d\s*/\s*\d", c[k]): bad.append(f"{k} writes a tally with a slash: write '4 of 5'")
    for k in ("youtube_description", "tiktok_caption"):
        if AFFILIATE not in c[k]: bad.append(f"{k} lacks the affiliate sentence")
    if c["tiktok_caption"].count("#") > 3: bad.append("tiktok_caption has more than 3 hashtags (the social repo's intake allows 3)")
    src = piece["sources"]
    if any(not p.get("maker") for p in src["photos"]): bad.append("a photo in sources has no maker")
    if re.search(r"amazon|amzn", json.dumps(src), re.I): bad.append("sources names an Amazon address")
    if bad: sys.exit("piece refused:\n - " + "\n - ".join(bad))


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: sys.exit(f"FAILED {cmd[0]}\n{r.stderr[-1500:]}")
    return r.stdout


def main():
    t0 = time.time()
    piece_file, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    piece = json.loads(piece_file.read_text(encoding="utf-8"))
    intake(piece)
    work = HERE / "work" / piece["slug"]; work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    (out / "DONE.json").unlink(missing_ok=True)
    photos = {}
    for side in ("claude", "gpt"):                      # the makers' photos, already cut out of their ground (alpha only)
        src = piece_file.parent / piece[side]["photo"]
        if "A" not in Image.open(src).getbands(): sys.exit(f"{src.name} has no transparency: cut the product out of its ground first (alpha only)")
        shutil.copyfile(src, work / f"{side}.png"); photos[side] = f"work/{piece['slug']}/{side}.png"
    tl = voice(piece, work)
    scene = dict(tl, photos=photos, piece={k: v for k, v in piece.items() if k not in ("copy", "sources")})
    (work / "scene.json").write_text(json.dumps(scene), encoding="utf-8")
    frames = work / "frames"
    res = json.loads(run(["node", str(HERE / "render.mjs"), "--scene", "scene.html", "--timeline", str(work / "scene.json"), "--out", str(frames)]).strip().splitlines()[-1])
    if res["logs"]: print("page said:", res["logs"])
    colour = "scale=in_color_matrix=bt601:in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p"
    run([FFMPEG, "-y", "-v", "error", "-framerate", "30", "-i", str(frames / "f%05d.jpg"), "-i", str(work / "audio.wav"), "-vf", colour,
         "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-r", "30", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(out / "video.mp4")])
    run([FFMPEG, "-y", "-v", "error", "-i", str(out / "video.mp4"), "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "27",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out / "phone.mp4")])
    if tl["duration"] > 90 or (out / "video.mp4").stat().st_size > 60e6: sys.exit("video.mp4 is over the publisher's limits (90 s, 60 MB)")
    # contact sheet: 14 frames across the whole video, each beat when it is complete, 7 by 2
    n, cw, ch, gap = res["frames"], 300, 533, 6
    L, S = {k: v[0] for k, v in tl["lines"].items()}, tl["stamps"]
    at = [L["n2"] - .3, L["n3"] - .5, L["n4"] - .55, L["n4"] + 1.0, L["n5"] - .55, S[0] - .1, S[1] + .35, S[-2] + .35, L["n6"] - .4, L["n6"] + .8,
          L["n7"] - .5, L["n8"] - .4, L["n8"] + .95, tl["duration"] - .2]
    sheet = Image.new("RGB", (7 * cw + 8 * gap, 2 * ch + 3 * gap), (40, 40, 40))
    for i in range(14):
        im = Image.open(frames / f"f{min(n - 1, round(at[i] * 30)):05d}.jpg").convert("RGB").resize((cw, ch), Image.LANCZOS)
        sheet.paste(im, (gap + (i % 7) * (cw + gap), gap + (i // 7) * (ch + gap)))
    sheet.save(out / "sheet.jpg", quality=88)
    shutil.copyfile(piece_file, out / "piece.json")
    (out / "copy.json").write_text(json.dumps(piece["copy"], indent=1, ensure_ascii=False), encoding="utf-8")
    sources = dict(piece["sources"], voice_and_sound={
        "voices": "Kokoro-82M (Apache-2.0), run locally on CPU: narrator af_heart at 1.14x, judge bf_emma at 1.3x (one clip per name, repeated unchanged at every ask). Synthetic, no real person's voice.",
        "effects": "One thud per stamp, three soft whooshes and one bell, synthesised with numpy in make.py. No music, no recorded sound."},
        fonts="Inter (SIL Open Font License 1.1), format/fonts; Georgia italic (Windows system font) for the quotes",
        tools="HTML and CSS drawn frame by frame in headless Chrome (format/scene.html, format/render.mjs), ffmpeg-static; no generative image or video model")
    (out / "sources.json").write_text(json.dumps(sources, indent=1, ensure_ascii=False), encoding="utf-8")
    done = {"slug": piece["slug"], "finished": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": tl["duration"], "frames": n, "size": "1080x1920", "fps": 30,
            "under_an_interface": res["unsafe"], "make_wall_s": round(time.time() - t0, 1), "chrome_s": res["render_s"],
            "files": {f: (out / f).stat().st_size for f in ["video.mp4", "phone.mp4", "sheet.jpg", "piece.json", "copy.json", "sources.json"]}}
    (out / "DONE.json").write_text(json.dumps(done, indent=1), encoding="utf-8")
    print(json.dumps(done))


if __name__ == "__main__":
    main()
