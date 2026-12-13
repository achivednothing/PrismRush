"""Make the local two-second SDR chart. Never use downloaded media in tests."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
folder = root / 'review'
folder.mkdir(exist_ok=True)
source = folder / 'Source.mp4'
if source.exists():
    raise SystemExit('review/Source.mp4 exists. Use a clean checkout or move it first.')
subprocess.run([
    'ffmpeg', '-v', 'error', '-nostdin', '-n', '-f', 'lavfi', '-i',
    'testsrc2=size=270x480:rate=24:duration=2', '-f', 'lavfi', '-i',
    'sine=frequency=440:sample_rate=48000:duration=2', '-vf',
    'drawbox=10:10:100:60:0x806650:t=fill,drawbox=150:10:100:60:white:t=fill',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '12', '-colorspace', 'bt709',
    '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', str(source)
], check=True)
print('Created review/Source.mp4')
