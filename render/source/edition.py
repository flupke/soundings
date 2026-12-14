"""Assemble the portable three-scene edit after rendering the camera pass."""
import argparse
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stage
import pocket
import sections
import gate
from scale import ROOT, LENGTH, FPS
from film import PICTURE, TAKE, COUNT, PILOT

BRUSH_DETAILS=stage.BRUSH[stage.BRUSH.index('BIRTH   '):]
GUIDE='''SOUNDINGS     /     One thread, two voices

HOME   Fit the graph under the pointer.
TAB    Enter or leave the selected group.

Choose a scene in the top right, then press
Home over the node editor. Try these controls
in the modifier tab.

01    THE DIVE       /     Signals
      At frame 2261, lower Generations to 1.
      Open the Aperture and change Tilt.
      The plane of focus follows the red nib.

02    INSIDE THE FOLD       /     Fractal
      Go to frame 2620 in both scenes.
      Move Reveal from 0 to 1. Change Turn
      and Slant to cut across the inner folds.
      Orbit with the middle mouse button.
      Curl weight changes the fold itself.
      One stop doubles the magnification.

03    BRANCHING INSTRUMENT       /     Seed
      Set Bristles to 1 and Generations to 4.
      Set Cycles to 0, then move Phase by hand.
      Restore Cycles to 1 and press Space.

THE FILM
Play Soundings.mp4 with sound. Watch.html adds
a scale ruler and story notes. Keep Optics.mp4
and Score.wav beside this file.

The first two scenes share a camera and five
layers of 3D Grease Pencil drawings. Visibility
was sampled along the camera path. The Lens
modifier changes only the strokes. Compositing
contains the iris, glare and paper grain.

The first scene uses a ray-marched camera pass.
The second rebuilds the same field on a grid.
Its repeat zone squares and twists the space
around a moving axis. The material engraves
the surface as the sound waves pass through.
Reveal replaces the surface with cross sections.
Fractal and Seed are both reusable assets.

''' + BRUSH_DETAILS

def track(scene):
    music=ROOT/'Score.wav'
    assert music.exists()
    editor=scene.sequence_editor_create()
    strip=editor.strips.new_sound('Soundings   |   Score',str(music),1,1)
    assert strip.duration==strip.content_duration==COUNT
    scene.render.use_sequencer=False
    scene.sync_mode='AUDIO_SYNC'
    scene.use_audio_scrub=False
    return strip

def assemble(path,out,proof=False):
    s=bpy.data.scenes[PICTURE]
    o=next(ob for ob in s.objects if ob.type=='GREASEPENCIL')
    need=len(PILOT) if proof else COUNT
    assert all(len(layer.frames)==need for layer in o.data.layers)
    assert path.is_file()
    tex=gate.fit(s,path,need)
    print('Gate',tex.image.name,tex.image.size[:],tex.image.frame_duration,flush=True)
    assert tuple(tex.image.size)==(3840,2160)
    assert tex.image.frame_duration==need
    s.eevee.taa_samples=5
    s.camera.data.passepartout_alpha=.98
    s.camera.data.display_size=.42
    s.render.filepath='//renders/Dive-'
    strip=track(s)
    print('Sound',strip.sound.filepath,strip.duration)
    s['Viewing']='Use Rendered camera view for the ink and the compositor. The finished film is Soundings.mp4.'
    s['Files']='Keep Optics.mp4 and Score.wav in this directory.'
    s['Nodes']='For the live 3D volume, choose scene 02. Scene 03 is a fully procedural branching brush.'
    s['Drawing']='Five Grease Pencil layers. Adjust the modifier or edit a drawing at its native frame.'
    folded=bpy.data.scenes.new('Volume')
    m=pocket.animate(folded,fps=FPS,resolution=88,film=s)
    sections.build(m)
    folded.frame_set(2620)
    folded.render.filepath='//renders/Fold-'
    folded.render.use_overwrite=False
    folded['Volume']='This is a live lower resolution model of the same recurrence. Orbit with the middle mouse button.'
    folded['Timing']='One stop of magnification doubles the scale. The property is keyed to the camera path.'
    m['Material']='Open Moving etching in the Shader Editor to inspect the four wavefronts.'
    track(folded)
    sections.asset(folded,m)
    lab=bpy.data.scenes.new('Ink')
    root=stage.branch(lab)
    lab.render.filepath='//renders/Branch-'
    preview=ROOT/'.work'/'ink-preview.png'
    if preview.is_file():
        with bpy.context.temp_override(id=root):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=str(preview))
    memo=stage.document('Read me   |   Soundings',GUIDE)
    s.frame_set(1 if proof else 2620)
    stage.furnish(s,o,memo)
    for scene in [s,folded,lab]:
        if scene.compositing_node_group:
            assert all(n.scene==scene for n in scene.compositing_node_group.nodes if n.type=='R_LAYERS')
        print('Scene',scene.name,scene.view_layers[0].objects.active.name,
              scene.frame_current,scene.frame_end,scene.render.engine,flush=True)
    stage.save(out)

if __name__=='__main__':
    assert bpy.app.background
    opts=argparse.ArgumentParser()
    opts.add_argument('--proof',action='store_true')
    opts.add_argument('--gate',type=Path)
    opts.add_argument('--output',type=Path)
    args=opts.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    optics=args.gate or (TAKE/'gate.mp4' if args.proof else ROOT/'Optics.mp4')
    dest=args.output or (ROOT/'.work'/'proof.blend' if args.proof else ROOT/'Soundings.blend')
    assemble(optics.resolve(),dest.resolve(),args.proof)
