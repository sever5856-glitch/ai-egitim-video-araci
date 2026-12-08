from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1080, 1920


def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path(r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf"),
    ]
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Eğitim metninden dikey kısa video üretir.")
    parser.add_argument("--topic", required=True, help="Video başlığı/konusu")
    parser.add_argument("--script", help="UTF-8 metin dosyası; boş satırlar sahneleri ayırır")
    parser.add_argument("--duration", type=int, default=45, help="Script verilmezse taslak hedef süresi (saniye)")
    parser.add_argument("--voice", default="", help="Windows SAPI ses token'ı veya görünen adı")
    parser.add_argument("--output", default=str(ROOT / "output"), help="Çıktı klasörü")
    return parser.parse_args()


def load_scenes(topic: str, script_path: str | None, duration: int) -> list[str]:
    if script_path:
        raw = Path(script_path).read_text(encoding="utf-8-sig")
        scenes = [part.strip() for part in raw.split("\n\n") if part.strip()]
        if not scenes:
            raise ValueError("Metin dosyasında içerik bulunamadı.")
        return scenes
    # Bu, yalnızca yer tutucu taslaktır; konuya dair yapay zekâ araştırması yapmaz.
    return [
        f"{topic}: temel bir giriş",
        f"Bu kısa videoda {topic} konusunu adım adım ele alıyoruz.",
        "Konuyu kendi kaynaklarınla doğrulanmış açıklama ve örneklerle genişlet.",
        "Önemli noktaları gözden geçir ve öğrendiklerini not et.",
    ][:max(1, min(8, duration // 8))]


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    words = text.split()
    lines: list[str] = []
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if line and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def create_card(text: str, index: int, destination: Path) -> None:
    backgrounds = [(15, 32, 63), (20, 54, 80), (26, 48, 75), (20, 61, 68)]
    image = Image.new("RGB", (WIDTH, HEIGHT), backgrounds[(index - 1) % len(backgrounds)])
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((64, 250, WIDTH - 64, HEIGHT - 250), radius=42, fill=(248, 249, 252))
    draw.text((112, 320), "ÖĞRENME KARTI", font=get_font(34, True), fill=(37, 91, 150))
    font = get_font(58, True)
    lines = wrap_text(text, font, WIDTH - 240, draw)
    line_height = 82
    total_height = len(lines) * line_height
    y = (HEIGHT - total_height) // 2
    for line in lines:
        draw.text((WIDTH // 2, y), line, font=font, fill=(25, 35, 50), anchor="mm")
        y += line_height
    draw.text((WIDTH // 2, HEIGHT - 330), f"{index:02d}", font=get_font(38, True), fill=(75, 90, 110), anchor="mm")
    image.save(destination, quality=92)


def format_srt(seconds: float) -> str:
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


def main() -> int:
    args = parse_args()
    if args.duration < 8:
        print("--duration en az 8 saniye olmalı.", file=sys.stderr)
        return 2
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("FFmpeg bulunamadı. Kurup PATH'e ekleyin: https://ffmpeg.org/download.html", file=sys.stderr)
        return 2
    scenes = load_scenes(args.topic, args.script, args.duration)
    out_dir = Path(args.output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in args.topic.lower()).strip("_")[:48] or "egitim_videosu"
    video_path = out_dir / f"{safe_name}.mp4"
    srt_path = out_dir / f"{safe_name}.srt"

    with tempfile.TemporaryDirectory(prefix="ai-egitim-") as temp_name:
        temp = Path(temp_name)
        text_file = temp / "narration.txt"
        wav_file = temp / "narration.wav"
        text_file.write_text("\n\n".join(scenes), encoding="utf-8")
        tts_script = ROOT / "scripts" / "tts.ps1"
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(tts_script), "-TextFile", str(text_file), "-OutputFile", str(wav_file)]
        if args.voice:
            command.extend(["-Voice", args.voice])
        try:
            subprocess.run(command, check=True, capture_output=True, text=True, timeout=300)
        except FileNotFoundError:
            print("PowerShell bulunamadı; bu MVP Windows'ta çalıştırılmalıdır.", file=sys.stderr)
            return 2
        except subprocess.CalledProcessError as exc:
            print(f"Windows seslendirme başarısız oldu: {exc.stderr or exc.stdout}", file=sys.stderr)
            return 1
        if not wav_file.exists() or wav_file.stat().st_size == 0:
            print("Seslendirme WAV dosyası oluşturulamadı.", file=sys.stderr)
            return 1

        # Ses süresini ffprobe ile al; sahneleri metin uzunluğuna göre paylaştır.
        ffprobe = shutil.which("ffprobe")
        audio_duration = float(args.duration)
        if ffprobe:
            probe = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(wav_file)], check=True, capture_output=True, text=True)
            audio_duration = max(1.0, float(probe.stdout.strip()))
        weights = [max(1, len(scene)) for scene in scenes]
        total_weight = sum(weights)
        durations = [audio_duration * weight / total_weight for weight in weights]

        concat_file = temp / "slides.txt"
        lines: list[str] = []
        elapsed = 0.0
        srt_entries: list[str] = []
        for index, (scene, duration) in enumerate(zip(scenes, durations), start=1):
            image_path = temp / f"slide_{index:03}.png"
            create_card(scene, index, image_path)
            escaped = str(image_path).replace("\\", "/").replace("'", "'\\''")
            lines.extend([f"file '{escaped}'", f"duration {duration:.3f}"])
            srt_entries.append(f"{index}\n{format_srt(elapsed)} --> {format_srt(elapsed + duration)}\n{scene}\n")
            elapsed += duration
        lines.append(lines[-2])  # concat demuxer için son kareyi sabit tut
        concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        srt_path.write_text("\n".join(srt_entries), encoding="utf-8-sig")
        render = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-i", str(wav_file), "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=30", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(video_path)]
        try:
            subprocess.run(render, check=True, timeout=1800)
        except subprocess.CalledProcessError:
            print("FFmpeg render işlemi başarısız oldu.", file=sys.stderr)
            return 1
    print(f"Video: {video_path}\nAltyazı: {srt_path}")
    print("Not: Otomatik AI araştırması veya sosyal medya paylaşımı yapılmadı; içeriği ve altyazıları yayınlamadan önce kontrol et.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
