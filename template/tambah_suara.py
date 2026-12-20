"""Pasang narasi suara + musik latar pelan ke video Reels senjahari66.

Pemakaian:
    python3 template/tambah_suara.py YYYY-MM-DD/senjahari66-reel-NN.mp4 NARASI.mp3 [YYYY-MM-DD]

- Narasi (suara) dinormalkan ke sekitar -15 LUFS dan dimulai 0,4 dtk setelah video mulai.
- Musik latar dipilih bergiliran dari musik/ (sama seperti tambah_musik.py), dibuat pelan
  (sekitar -32 LUFS) di bawah suara, fade-in 0,8 dtk dan fade-out 2 dtk.
- Video harus minimal 1 dtk lebih panjang dari narasi; kalau tidak, skrip berhenti
  dengan pesan galat (render ulang video sesuai panjang narasi).
- Video tidak di-encode ulang (copy), hanya audio yang diganti. File asli ditimpa.
"""
import datetime as dt
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
JEDA = 0.4


def durasi(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])


def main():
    video = os.path.abspath(sys.argv[1])
    narasi = os.path.abspath(sys.argv[2])
    tanggal = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(os.path.dirname(video))
    lagu = sorted(glob.glob(os.path.join(ROOT, "musik", "musik-*.m4a")))
    if not lagu:
        sys.exit("Folder musik/ kosong")
    hari = (dt.date.fromisoformat(tanggal) - dt.date(1970, 1, 1)).days
    pilih = lagu[hari % len(lagu)]
    d = durasi(video)
    dn = durasi(narasi)
    if d < dn + JEDA + 0.6:
        sys.exit(f"Video {d:.1f} dtk lebih pendek dari narasi {dn:.1f} dtk: render ulang video "
                 f"minimal {dn + JEDA + 2:.0f} dtk")
    ms = int(JEDA * 1000)
    fc = (f"[1:a]loudnorm=I=-15:TP=-1.5:LRA=7,adelay={ms}|{ms},apad,atrim=0:{d:.3f}[v];"
          f"[2:a]atrim=0:{d:.3f},asetpts=N/SR/TB,loudnorm=I=-32:TP=-8:LRA=11,"
          f"afade=t=in:d=0.8,afade=t=out:st={max(d - 2, 0):.3f}:d=2[m];"
          f"[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]")
    tmp = video + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", narasi,
                    "-stream_loop", "-1", "-i", pilih, "-filter_complex", fc,
                    "-map", "0:v:0", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                    "-t", f"{d:.3f}", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, video)
    print(f"Narasi {dn:.1f} dtk + musik {os.path.basename(pilih)} -> "
          f"{os.path.relpath(video, ROOT)} ({d:.1f} dtk)")


if __name__ == "__main__":
    main()
