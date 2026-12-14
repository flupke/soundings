"""An independent, script-free copy of the live 3D field for Blender."""
import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stage
import pocket
import sections
from scale import clock, FPS, ROOT

TEXT='''MICROSCOPE     /     Soundings

HOME   Fit the nodes under the pointer.
TAB    Enter or leave a selected group.

The middle mouse button orbits the volume.
Numpad 0 returns to the camera.

1. Find Fractal in the modifier tab.
2. Drag Reveal from 0 to 1.
3. Move Turn and Slant to slice across a fold.
4. Change Curl weight to bend the space.
5. Increase Magnification by one to go twice
   as deep. Scrub to return to the camera path.

The opening arch is the call at frame 3511.
Try 402, 2261 and 2620 in the same view.
Lower Resolution for quicker updates.

THE FIELD
Each iteration squares a point about an axis
and twists the result. A repeat zone measures
where the point escapes. A grid of distances
gives the surface its shape.

THE CUT
Each triangle crossing a cutting plane gives
two points. Connect each pair, then weld
neighbouring segments into a contour.

THE LIGHT
In the Shader Editor, open Moving etching.
The four voices carry the same timing and
position as the ripples in the film.

This study is silent and has no external files.
Fractal is an asset you can append elsewhere.
'''

def build(path):
    assert bpy.app.background
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    o=pocket.animate(s)
    sections.build(o)
    s.camera.data.clip_start=.01
    s.camera.data.passepartout_alpha=.97
    s.use_audio_scrub=False
    s.render.filepath='//renders/Fold-'
    s.render.use_overwrite=False
    sections.asset(s,o)
    # From this angle the wavefront rises behind the exposed contours.
    m=o.modifiers[0]
    for name,value in [('Slices',85),('Turn',-.37),('Slant',.78),('Reveal',.587)]:
        key=m.node_group.interface.items_tree[name].identifier
        getattr(m.properties.inputs,key).value=value
    o.update_tag()
    s.frame_set(3511)
    s['Study']='A view of the fold without the camera plate or the film drawings.'
    for t,name in [(0.,'The current'),(6.69,'A rising fifth'),(18.94,'The arch'),
                   (22.55,'Through the ink'),(35.1,'Touch'),(36.16,'Eight arms'),
                   (38.64,'A sea of voices'),(45.61,'Learn the rising note'),
                   (50.45,'A smaller life'),(54.59,'Return to paper')]:
        s.timeline_markers.new(name,frame=round(clock(t)*FPS)+1)
    memo=stage.document('Read me   |   Microscope',TEXT)
    stage.furnish(s,o,memo)
    assert not bpy.utils.blend_paths()
    stage.save(path)

if __name__=='__main__':
    dest=sys.argv[-1] if '--' in sys.argv else 'Microscope.blend'
    build((ROOT/dest).resolve())
