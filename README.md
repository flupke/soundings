# Soundings

[Watch the film with sound](https://flupke.github.io/soundings/) · [Rebuild it from source](render/source/BUILD.md)

![A red thread curls into a spiral of blue and gold light](poster.jpg)

A red thread slips out of a black current. Somewhere below, two gold notes rise a fifth. Red answers, follows the call and finally touches its source. Listen again at 52 seconds. Red now sings the rising notes, and something smaller answers from inside its tip.

The shot lasts 72 seconds. Each time the opening composition returns, the camera is a trillion times deeper. Drag the red scale marker in the player to explore the descent. Press **N** for story notes or **F** for full screen.

## How it was made

The first experiments used Blender's Grease Pencil and Geometry Nodes to follow a particle through turbulence. From behind the particle, a turn could look like a change of scale. The breakthrough was to let a line the viewer had already seen grow wide enough to enter. The camera keeps moving inward, with a fixed field of view.

Blender MCP let us build and inspect the scenes in a live Blender session. The Python scripts here construct the node graphs, drawings and materials through Blender's own API. You can run them in background mode without MCP.

### A world inside a stroke

[The camera path](render/source/track.py) and [the field](render/source/scale.py) share a coordinate system. Each fold stretches, squares and twists space around another axis. After 72 folds the orientation and shapes repeat at a scale of one trillion to one. Each exposure uses coordinates relative to the current field width, keeping tiny movements numerically accurate.

[A CUDA ray marcher](render/source/sea.cu) samples this field in 3D. A tilted seven-blade aperture throws distant filaments out of focus. Eight shutter positions capture movement during each exposure. The result is a sequence of linear half-float EXRs.

### Ink that grows

[Each branching stroke](render/source/delta.py) carries an advancing tip. A daughter starts when that tip reaches her fork, inherits the tangent there and curls in a new plane. The process runs four generations deep. The same motion drives the sound waves and the red and gold exchange.

[Blender](render/source/film.py) draws five Grease Pencil layers over the field. [Geometry Nodes](render/source/lens.py) widen and fade strokes according to their distance from a tilted plane of focus. [The compositor](render/source/light.py) adds bloom and paper grain. These passes produce 4,320 PNGs at 3840 × 2160 and 60 fps.

### How the loop closes

[The score](render/source/score.py) synthesizes the notes and ambience in Python. Reverb tails wrap around to the beginning of the 48 kHz stereo buffer. Each video frame spans exactly 800 audio samples. Frame 4,321 would duplicate the opening, so the sequence stops at 4,320.

For the web version we encoded three copies of the score together and kept the middle pass, giving the AAC encoder musical context on both sides. [The player](player.js) appends the next 4,320 frames and 3,375 AAC packets to the same Media Source timeline before the current pass ends. It keeps the selected resolution in the tab so subsequent passes can play offline. Browsers without Media Source support fall back to ordinary MP4 playback, which can pause at the join.

## Render it yourself

Start in `render/`. This keeps generated files separate from the published HD movie at the repository root. The [build guide](render/source/BUILD.md) lists the tested versions, commands and storage requirements.

1. **Try the brush with Blender alone.** Run the following from the repository root with Blender 5.2.3 on your path.

   ```sh
   cd render
   mkdir -p .work
   blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python source/stage.py
   ```

2. **Open `Living-Ink.blend`.** Select the brush, open Geometry Nodes and press **Home**. Set **Cycles** to zero and drag **Phase** to watch the forks form. The second study, `Microscope.blend`, builds the 3D field as editable contour lines.

3. **Render the film.** Follow sections 2 through 4 of the guide. The production path uses NVIDIA CUDA, Blender, Python and FFmpeg. Try the four small views or the 22-frame 4K pilot before the full render. Allow several hours and about 180 GB for the full build.

4. **Explore the result.** The build creates `Soundings.blend`, the editable three-scene project, and `Soundings.mp4`, the master. Keep `Optics.mp4` and `Score.wav` alongside the Blender project. Run [`./Loop.sh`](render/Loop.sh) from `render/` with FFmpeg and mpv for continuous local playback.

The repository includes the generators and web encodes. The multi-gigabyte Blender scenes, EXRs and full-resolution PNG sequence are generated locally.
