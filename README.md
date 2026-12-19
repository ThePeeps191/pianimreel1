# Which one is π?

[Watch the reel](https://thepeeps191.github.io/pianimreel1/) · [Download the full-resolution MP4](https://thepeeps191.github.io/pianimreel1/Which-One-Is-Pi-Zoom.mp4) · [Cover art](Which-One-Is-Pi-Cover.jpg) · [Original score](work/score.wav)

Two rotating arms draw nearly identical curves. One outer arm moves at π times the speed of the inner arm. The other moves at 22/7 times that speed. Can you spot which is which?

The final cut runs for 30 seconds at 1080 × 1920 and 60 fps, with stereo audio. The two close-ups use 60× and 15,000× magnification. The MP4 has SHA-256 digest `f812b8b7a82d1e4259965dedef34f20fc62642f191af89d63eabed775eb96c7a`.

## Rebuild

Use Python 3.14, GNU Make, FFmpeg with libx264 and AAC, and ffprobe. The original render uses macOS Baskerville from the system Fonts folder. The math glyphs come from Matplotlib's STIX fonts. Set `REEL_FONT` to your own serif font file on a system without Baskerville. A different font or encoder version can change the output.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make all
make verify
```

`make art` renders the cover and video poster. `make score` synthesizes the score. `make video` regenerates the score, streams 1,800 frames through FFmpeg and muxes the full-resolution MP4. These commands replace the corresponding rendered files.

## Project files

- [Animation](work/film.py) calculates the paths, cameras, lettering and timing. The arms start at the top. Their angles are measured from the same fixed axis.
- [Encoder](work/encode.py) renders the frames in order. [Score](work/score.py) synthesizes the music and sound effects from a fixed seed.
- [Cover](work/cover.py) and [poster](work/poster.py) draw the two artwork assets.
- [Contact sheet](work/sheet.py) assembles previews. From the work directory, run `python film.py 0 8 23` and then `python sheet.py 3 280 0 8 23`.
- [Production notes](reel-plan.md) record the initial storyboard. The final cut uses the larger zooms described above.

GitHub Pages serves only `main:/docs`. This folder contains the player HTML, a poster, the MP4 and a marker that disables Jekyll. The production files are public in this repository and excluded from the deployed site. To preview the page locally, run `python -m http.server 8000 --directory docs`.

Visual inspiration came from [@mathswithmuza's reel about √2](https://www.instagram.com/p/DfgZgSZxxox/). All frames and music in this project are generated here. The original reference video is not used by the renderer.
