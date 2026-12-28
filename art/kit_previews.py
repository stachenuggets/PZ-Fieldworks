"""Make the six companion GIFs from the existing Fieldworks Blender reels.

Run with desktop Python, Pillow, NumPy and FFmpeg on PATH. No Blender
installation or game data are needed. WheelHoe.gif is retained. Use
--injector separately after rendering art/injector_action.py -- --render.
"""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

import catalogue as c


ART = Path(__file__).resolve().parent
DOCS = ART.parent / "docs"
SIZE = (848, 530)
GIF_RATE = 25  # A 40 ms delay is supported by browsers and desktop viewers.
SERVICE = [
    ("BagMower_EmptyBag", "Bagging Mower", "Empty the", "Catcher", "GRASS COLLECTION BAG", 52),
    ("SprayLine", "Sprinkler Line", "Set the", "Sprinkler", "HOSE REEL AND STAKE", 55),
]
INJECTOR = ("ChemicalInjector", "Pipe connection", "Chemical", "Injector", "COUPLING AND SELECTOR", 85)


def source(reel, fps, size, count):
    path = DOCS / f"Fieldworks-{reel}.mp4"
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,r_frame_rate,nb_frames", "-of", "json", str(path),
    ])
    stream, = json.loads(probe)["streams"]
    if (stream["width"], stream["height"]) != size or stream["r_frame_rate"] != f"{fps}/1" \
            or int(stream["nb_frames"]) != count:
        raise ValueError(f"{path.name} no longer matches its Blender timeline")
    return path


def decode(path, start, count, size):
    # Trim in decoded source frames, before any cadence conversion. Both
    # endpoints are independent of MP4 keyframe locations and time rounding.
    w, h = size
    video = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-an",
        "-vf", f"trim=start_frame={start}:end_frame={start+count},"
               f"setpts=PTS-STARTPTS,scale={w}:{h}:flags=lanczos",
        "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ])
    if len(video) != w * h * 3 * count:
        raise ValueError(f"Short take in {path.name} at frame {start}")
    return np.frombuffer(video, np.uint8).reshape(count, h, w, 3)


def plate(index):
    # Match the print layout used by reel.py, including its inset camera.
    _, machine, title, subject, detail, poses = INJECTOR if index == 2 else SERVICE[index]
    c.start(540, 900)
    c.rect(0, 0, 540, 147, c.INK)
    c.emblem(36, 42, 78)
    c.ink(129, 55, "FIELDWORKS", "ROCKEB", 51, c.PAPER, width=373)
    c.rect(0, 147, 540, 157, "#de5829")
    c.rect(0, 157, 540, 163, c.GOLD)
    c.ink(42, 213, machine.upper(), "consolab", 24, c.RED, spacing=1)
    c.ink(498, 213, f"{(poses-1)/30:.2f} S   ACTION", "consolab", 22, c.INK, "rt", spacing=1)
    c.ink(40, 267, title, "ROCKB", 76, c.INK, width=451)
    c.ink(40, 349, subject, "ROCKB", 76, c.INK, width=452)
    c.rect(40, 457, 500, 823, c.INK)
    c.ink(61, 792, detail, "consolab", 20, c.PAPER, spacing=2)
    dots = 3 if index == 2 else 2
    for k in range(dots):
        x = 490 - 14*(dots-k)
        c.rect(x, 796, x+8, 805, c.GOLD if k == index else "#447266")
    c.ink(41, 857, "BLENDER   /   ANIMATION PREVIEW", "consolab", 18, c.INK, spacing=1)
    return c.im.resize((540, 900), c.resample)


def service_frame(index, panel, source_frame, frame):
    shot = Image.fromarray(source_frame)
    if index == 0:
        # Follow the lift with the same eased rise and fall as service_motion.py.
        def ease(a, b):
            u = min(1, max(0, ((frame-5)/51-a)/(b-a)))
            return u*u*(3-2*u)
        lift = ease(.105, .455) - ease(.666, .96)
        tip = ease(.326, .558) - ease(.6, .806)
        y = round(346 - 132*lift - 50*tip)
        crop = (215, y, 609, y+277)
    elif index == 1:
        crop = (84, 365, 540, 685)
    else:
        crop = (249, 326, 705, 646)
    page = Image.new("RGB", (1440, 900))
    page.paste(panel)
    page.paste(shot.resize((900, 900), c.resample), (540, 0))
    page.paste(shot.crop(crop).resize((456, 320), c.resample), (42, 459))
    return np.asarray(page.resize(SIZE, c.resample))


def encode(name, frames, source_rate, panel=None):
    n = len(frames)
    samples = round(n * GIF_RATE / source_rate)
    # Sample one cycle at equal phases. Never append the first pose again.
    indices = [round(i*n/samples) for i in range(samples)]
    selected = np.stack([service_frame(*panel, frames[i], i) if panel else frames[i]
                         for i in indices])
    total_cs = round(n * 100 / source_rate)
    last_cs = total_cs - (samples-1) * (100 // GIF_RATE)
    # A single palette and image-anchored dithering keep still areas quiet.
    data = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-video_size", f"{SIZE[0]}x{SIZE[1]}", "-framerate", str(GIF_RATE), "-i", "-",
        "-filter_complex", "split[p][v];[p]palettegen[colors];"
                           "[v][colors]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
        "-loop", "0", "-final_delay", str(last_cs), "-f", "gif", "-",
    ], input=selected.tobytes())
    # Validate every composited frame, including the two sides of the seam.
    elapsed = 0
    with Image.open(BytesIO(data)) as gif:
        if gif.size != SIZE or gif.n_frames != samples or gif.info.get("loop") != 0:
            raise ValueError(f"Wrong GIF format for {name}")
        for i, expected in enumerate(selected):
            gif.seek(i)
            elapsed += gif.info["duration"]
            actual = np.asarray(gif.convert("RGB"), np.int16)
            if np.mean(np.abs(actual-expected)) > 6:
                raise ValueError(f"Unexpected frame {i} in {name}")
    if elapsed != 10 * total_cs:
        raise ValueError(f"Wrong playback duration for {name}")
    (DOCS / f"{name}.gif").write_bytes(data)
    print(f"{name}.gif  {samples} frames  {elapsed/1000:.2f} s  {len(data):,} bytes")


def injector():
    frames = []
    for n in range(1, INJECTOR[-1]+1):
        with Image.open(ART / "cache" / "injector_anim" / f"{n:04d}.png") as frame:
            if frame.size != (768, 768):
                raise ValueError(f"Wrong injector camera resolution at {n}")
            frames.append(np.asarray(frame.convert("RGB")))
    encode(INJECTOR[0], [frames[0]]*5 + frames + [frames[-1]]*10, 30, (2, plate(2)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--injector", action="store_true", help="Build ChemicalInjector.gif only")
    if parser.parse_args().injector:
        injector()
        return
    # reel.py repeats each inclusive range three times. Use the first take.
    times = json.loads((ART / "timing.json").read_text())
    path = source("Pushing", 60, (1440, 900), 3 * max(b for a, b in times.values()))
    for name, (first, last) in times.items():
        if name == "WheelHoe":
            continue
        start = 3 * (first - 1)
        encode(name, decode(path, start, last+1-first, SIZE), 60)

    # service_stage.py adds five lead-in and ten end poses to each action.
    path = source("Service", 30, (768, 768), sum(s[-1]+15 for s in SERVICE))
    start = 0
    for i, spec in enumerate(SERVICE):
        count = spec[-1] + 15
        encode(spec[0], decode(path, start, count, (768, 768)), 30, (i, plate(i)))
        start += count


if __name__ == "__main__":
    main()
