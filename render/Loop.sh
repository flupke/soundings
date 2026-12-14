#!/bin/sh
# Play the original 4K picture and stereo master on a single, unbroken clock.
set -eu
cd -- "$(dirname -- "$0")"

for tool in ffmpeg mpv
do
    command -v "$tool" >/dev/null || { echo "Soundings needs $tool." >&2; exit 1; }
done
for file in Soundings.mp4 Score.wav
do
    test -r "$file" || { echo "Keep $file beside Loop.sh." >&2; exit 1; }
done

# Both inputs are exactly 72 seconds. Copy the packets without encoding.
# mpv sees an endless stream and only needs a few seconds in memory.
ffmpeg -nostdin -loglevel fatal -xerror \
    -stream_loop -1 -an -i Soundings.mp4 \
    -stream_loop -1 -i Score.wav \
    -map 0:v:0 -map 1:a:0 -map_metadata -1 -map_chapters -1 \
    -c copy -f nut pipe:1 |
    mpv --force-media-title=Soundings --hwdec=nvdec,nvdec-copy,auto \
        --no-resume-playback --no-save-position-on-quit \
        --cache=yes --cache-on-disk=no --demuxer-max-bytes=96MiB \
        --demuxer-max-back-bytes=0 --demuxer-readahead-secs=3 "$@" -
