"""Pasang musik latar ke video Reels senjahari66 (ganti audio lama).

Pemakaian:
    python3 template/tambah_musik.py YYYY-MM-DD/senjahari66-reel-NN.mp4 [YYYY-MM-DD]

- Lagu dipilih bergiliran dari musik/musik-01..NN.m4a berdasarkan tanggal
  (hari ke-n sejak 1 Jan 1970, modulo jumlah lagu), jadi dua hari berturut-turut
  tidak memakai lagu yang sama.
- Musik diulang bila video lebih panjang dari lagu, dipotong pas durasi video,
  fade-in 0,8 dtk dan fade-out 2 dtk, dinormalkan ke sekitar -16 LUFS.
- Video tidak di-encode ulang (copy), hanya audio yang diganti.
- File asli ditimpa; nama lagu yang dipakai dicetak ke layar.
"""
import datetime as dt
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def durasi(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])


def main():
    video = os.path.abspath(sys.argv[1])
    tanggal = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(os.path.dirname(video))
    lagu = sorted(glob.glob(os.path.join(ROOT, "musik", "musik-*.m4a")))
    if not lagu:
        sys.exit("Folder musik/ kosong")
    hari = (dt.date.fromisoformat(tanggal) - dt.date(1970, 1, 1)).days
    pilih = lagu[hari % len(lagu)]
    d = durasi(video)
    tmp = video + ".tmp.mp4"
    af = (f"atrim=0:{d:.3f},asetpts=N/SR/TB,loudnorm=I=-16:TP=-1.5:LRA=11,"
          f"afade=t=in:d=0.8,afade=t=out:st={max(d - 2, 0):.3f}:d=2")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video,
                    "-stream_loop", "-1", "-i", pilih,
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-af", af, "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                    "-t", f"{d:.3f}", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, video)
    print(f"Musik: {os.path.basename(pilih)} -> {os.path.relpath(video, ROOT)} ({d:.1f} dtk)")


if __name__ == "__main__":
    main()
