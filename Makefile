PYTHON ?= python3
VIDEO = docs/Which-One-Is-Pi-Zoom.mp4

.PHONY: all art score video verify
all: art video

art:
	mkdir -p work/previews docs
	$(PYTHON) work/cover.py
	$(PYTHON) work/poster.py

score:
	$(PYTHON) work/score.py

video: score
	$(PYTHON) work/encode.py
	ffmpeg -v error -y -i work/picture.mp4 -i work/score.wav -map 0:v -map 1:a -c:v copy -af volume=-1.5dB -c:a aac -b:a 256k -movflags +faststart -metadata title='Which one is π?' $(VIDEO)

verify:
	ffprobe -v error -show_entries format=size,duration:stream=codec_name,width,height,avg_frame_rate,nb_frames,channels,sample_rate -of compact $(VIDEO)
	ffmpeg -v error -xerror -i $(VIDEO) -f null -
