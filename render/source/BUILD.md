# Rebuilding Soundings

From the repository root, run `cd render`. Run every command below from that directory. For a fresh build you can also copy `source/` and `Loop.sh` into an empty directory. The three generated Blender files open without Python add-ons or the build tools.

## 1. Build the two native instruments

This part needs only Blender. It builds the editable, eight-second Grease Pencil instrument and its asset thumbnail.

```sh
mkdir -p .work
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python source/stage.py
```

Open `Living-Ink.blend`. Set **Cycles** to zero and move **Phase**. In the **Birth** group, the arrival time at each fork becomes the start time for its children. Each repeat draws a generation and passes its tips to the next pass.

For the live 3D field, generate the path with Python, NumPy and SciPy, then build the nodes in Blender. This study needs no CUDA library or movie files.

```sh
python3 -B source/track.py --curve-only
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python source/microscope.py
```

Open `Microscope.blend`. At frame 2620, drag **Reveal** from 0 to 1. For each triangle, the graph finds all the cutting planes between its lowest and highest projected vertices. A copy of the face for each crossing gives a pair of endpoints. Connecting the pairs and welding their shared endpoints yields 3D contour lines. Every fifth line takes on a second pigment.

## 2. Build the camera and score

The film was made on Linux with Blender 5.2.3 LTS, an RTX 5090, CUDA 13.4, GCC 15 and FFmpeg 9.0.2 with H.264 and HEVC NVENC. The host used Python 3.14 with NumPy 2.5.4, SciPy 1.18.1, OpenImageIO 3.2.1.2 and PyOpenColorIO 2.6.0. Use the GPU architecture and compatible host compiler for your CUDA installation.

```sh
mkdir -p .work
nvcc -O3 -std=c++17 -arch=sm_120 -ccbin /usr/sbin/g++-15 --use_fast_math \
  -Xcompiler -fPIC --shared source/sea.cu -o .work/sea.so
python3 -B source/track.py
python3 -B source/score.py
```

`track.py` checks the sightline and forward motion at every frame before caching the path. `score.py` writes the 48 kHz stereo score. It also makes a short standalone chime in the work folder. Nothing plays during the build.

Try four small views in Blender before committing to a render. This command uses animation time, which slows down after contact.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python source/ocean.py -- --out .work/stills --size 25 --rays 12 --samples 8 \
  --times 6.69 34.55 36.16 45.61
```

## 3. Expose the film and draw the ink

Allow several hours and roughly 180 GB of free storage for the full build. For a smaller test, run the first two commands below. They expose and composite the same 22 frames used to judge focus, colour and the loop. You can reuse these exposures in the full pass.

```sh
python3 -B source/exposure.py --pilot
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python source/film.py -- --pilot
```

The pilot writes 22 stills to `.work/take/layers/`. The exposure pass checks for at least 36 GiB free even for the pilot. To test the encoders and Blender assembly on this small set, run the following after building the score. The pilot movie plays 22 widely spaced frames in under half a second. Inspect the individual stills for image quality.

```sh
python3 -B source/master.py --pilot
python3 -B source/plate.py --pilot
blender --background --factory-startup --disable-autoexec .work/take/layers.blend \
  --python-exit-code 1 --python source/edition.py -- --proof
blender --background --factory-startup --disable-autoexec .work/proof.blend \
  --python-exit-code 1 --python source/check.py -- --proof
```

For the complete 4,320 frames, run the following. Bake the drawings in two parts to keep peak memory down. Each layer has a frame for every exposure, including empty drawings.

```sh
python3 -B source/exposure.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python source/film.py -- --part
blender --background --factory-startup --disable-autoexec .work/take/reel.blend \
  --python-exit-code 1 --python source/film.py -- --finish
blender --background --factory-startup --disable-autoexec .work/take/negative.blend --render-anim
```

The CUDA pass accepts inclusive `--first` and `--last` frame numbers. It skips existing EXRs with valid headers. Blender skips existing PNGs. For a creative change, start in a fresh work folder or move the affected caches aside. Finish the EXRs for a range before compositing that range with `--render-anim`.

To see completed frames while the camera pass is still running, use this command in place of the last `--render-anim` command. It needs `negative.blend` and a running or completed `exposure.py`. It waits for the next EXR, composites in order and verifies the PNG chunks before moving each file into `.work/take/render/`. A wait of four minutes without a new input stops the command. Rerun it to continue.

```sh
blender --background --factory-startup --disable-autoexec .work/take/negative.blend \
  --python-exit-code 1 --python source/print_as_ready.py
```

## 4. Make the master and the editable file

```sh
python3 -B source/sequence.py
sha256sum --check --quiet Frames.sha256
python3 -B source/master.py
cp Frames/f2620.png Soundings.png
python3 -B source/plate.py
blender --background --factory-startup --disable-autoexec .work/take/negative.blend \
  --python-exit-code 1 --python source/edition.py
blender --background --factory-startup --disable-autoexec Soundings.blend \
  --python-exit-code 1 --python source/check.py
python3 -B source/inspect_cut.py Soundings.mp4
```

`sequence.py` checks the PNG chunks, dimensions, colour tags and audio clock. It uses GNU `cp` to preserve the originals in `Frames/` with copy-on-write where supported. On other filesystems allow another 45 GB. It verifies the new set against the source hashes before writing `Frames.sha256`. Existing files are never replaced. Keep that list with `Frames/` and `Score.wav` when you move the source for a new encode.

`master.py` encodes the Blender renders made from half-float originals. `plate.py` separately encodes the background as 10-bit HEVC 4:4:4 for the editable file. It looks for Blender's OpenColorIO configuration in `/usr/share/blender/`. Pass `--config /path/to/config.ocio` for another install. Blender interprets that layer as Filmic Log and restores the exposure in the Ocean material. A new render from this compact file can differ slightly from the master.

Run `./Loop.sh` with FFmpeg and mpv to play the master with the uncompressed score. Press **q** to quit. The optional `Watch.html` viewer can be built with `python3 -B source/screen.py --cli /path/to/am.mjs` using the external answer-me-with-html renderer. It also exports story notes to `Story.vtt`. The movie and Blender files are independent of that tool.

## 5. Change the descent

| Goal | Start in | What changes |
| --- | --- | --- |
| Change the 3D world | `scale.py`, `sea.cu`, `spores.cuh` | Axes, folds, ray steps, lens, light and suspended filaments |
| Retime a meeting | `track.py`, `signals.py`, `echo.py`, `score.py` | Route, calls, propagating rings and stereo notes |
| Change a drawing | `drift.py`, `delta.py`, `lantern.py`, `river.py` | Nib, recursive arms, bloom and black currents |
| Change the look in Blender | `ocean.py`, `lens.py`, `light.py` | Ink, focus, bokeh and paper |
| Edit the live studies | `pocket.py`, `etching.py`, `sections.py`, `sprout.py` | Volume, its animated material, contour cuts and the reusable brush |

A frame number `k` corresponds to `(k - 1) / 60` seconds. Use `phase(seconds)` to sample animation time and `clock(t)` to return to screen time. The frame after 4320 would repeat the first composition, so the file ends one frame earlier.

The camera and the red tip both move inward. The camera's field of view stays fixed. All geometry is expressed relative to the field width at that instant to keep the arithmetic precise. Magnification is `2 ** (zoom(t) - START)`.

For each unit axis `a`, the volume applies `p * (k + 2 * dot(p, a)) - a * dot(p, p)` and then rotates the result around that axis. The rotation depends on radius. The 72 linear scale factors multiply to a trillion. Repeating the sequence gives the next world its familiar shape. The live volume evaluates a finite grid of this recurrence. The CUDA image uses a separate ray marcher with higher surface detail and aperture sampling.
