"""Blender workspaces, the reusable ink asset and its standalone file."""
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sprout
from scale import ROOT

BRUSH='''LIVING INK     /     Soundings

HOME   Fit the nodes under the pointer.
TAB    Enter or leave the selected group.
SPACE  Play the eight-second loop.

Try these on Seed in the modifier tab.

1. Set Bristles to 1. Follow a single stroke.
2. Raise Generations from 1 to 5.
3. Set Cycles to 0 and move Phase slowly.
4. Change Bend and watch the children turn.
5. Set Cycles back to 1 to resume the pulse.

BIRTH   Each fork inherits its parent's time of
        arrival. The next generation grows there.

FLOW    The second wave follows the first
        by half a cycle.

BRUSH   Each filament splits into moving hairs
        with a common root.

For the glow, use Rendered camera view.
Seed is an asset you can append to any project.
This instrument runs entirely in Geometry Nodes.
'''

def choose(s,o):
    layer=s.view_layers[0]
    layer.update()
    for x in s.objects:x.select_set(x==o,view_layer=layer)
    layer.objects.active=o

def document(title,body):
    memo=bpy.data.texts.new(title)
    memo.write(body)
    memo.cursor_set(0)
    memo.use_fake_user=True
    return memo

def furnish(s,o,memo,zoom=21):
    window=bpy.context.window
    window.scene=s
    choose(s,o)
    useful={'Layout','Geometry Nodes','Shading','Animation'}
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='SPREADSHEET' and screen.name=='Geometry Nodes':
                with bpy.context.temp_override(window=window,screen=screen,area=a):
                    a.type='TEXT_EDITOR'
            space=a.spaces.active
            if a.type=='VIEW_3D' and screen.name in useful:
                space.use_local_camera=False
                space.region_3d.view_perspective='CAMERA'
                space.region_3d.view_camera_zoom=zoom if screen.name=='Layout' else 17
                space.overlay.show_overlays=False
                space.show_gizmo=False
                # Rendered mode falls back to solid on disk. Material preview
                # keeps the ink, the moving background and the world visible.
                space.shading.type='MATERIAL'
                space.shading.use_scene_world=True
                space.shading.use_scene_lights=True
                space.shading.use_compositor='CAMERA'
                space.shading.use_scene_world_render=True
                space.shading.use_scene_lights_render=True
            if a.type=='PROPERTIES' and screen.name in ('Layout','Geometry Nodes'):
                try:space.context='MODIFIER'
                except (TypeError,RuntimeError):pass
            if a.type=='TEXT_EDITOR':
                space.text=memo
                space.show_syntax_highlight=False
                space.show_region_ui=False
                space.show_word_wrap=True
                space.show_line_numbers=False
    import legend
    for g in bpy.data.node_groups:
        legend.arrange(g)
        for node in g.nodes:
            node.select=False
            if node.type not in ['GROUP','GROUP_INPUT','GROUP_OUTPUT']:continue
            node.use_custom_color=True
            if node.type=='GROUP':node.color=(.146,.318,.362)
            elif node.type=='GROUP_INPUT':node.color=(.453,.148,.079)
            else:node.color=(.386,.244,.092)
        active=next((x for x in g.nodes if x.type=='GROUP_INPUT'),None)
        if active is not None:g.nodes.active=active

def save(path):
    if path.exists():raise FileExistsError(path)
    if bpy.data.filepath:bpy.ops.file.make_paths_relative()
    print('Saving',path,flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=True)

def branch(s):
    o=sprout.instrument(s)
    choose(s,o)
    for k,title in [(1,'Spark'),(9,'First fork'),(37,'Crown'),(53,'Answer'),
                    (116,'Second pulse'),(157,'Other voice'),(236,'Return')]:
        s.timeline_markers.new(title,frame=k)
    s.sync_mode='FRAME_DROP'
    s.use_audio_scrub=False
    s.eevee.taa_samples=6
    s.camera.data.passepartout_alpha=.97
    s.frame_set(53)
    s.render.filepath=str(ROOT/'renders'/'Branch-')
    s.render.use_overwrite=False
    o.asset_mark()
    o.asset_data.description='Two waves of light grow through a live, branching Grease Pencil drawing. Change the tree and brush in the modifier.'
    for tag in ['Grease Pencil','Geometry Nodes','Soundings']:o.asset_data.tags.new(tag)
    o['Drawing']='Move Phase with Cycles set to zero to follow the wave by hand.'
    return o

def thumbnail(s,o):
    path=ROOT/'.work'/'ink-preview.png'
    path.parent.mkdir(exist_ok=True,parents=True)
    w,h=s.render.resolution_x,s.render.resolution_y
    original=s.render.filepath
    lens=s.camera.data.lens
    s.render.filepath=str(path)
    s.render.resolution_x=s.render.resolution_y=480
    s.camera.data.lens=lens*w/h
    s.render.use_overwrite=True
    bpy.ops.render.render(write_still=True)
    with bpy.context.temp_override(id=o):
        bpy.ops.ed.lib_id_load_custom_preview(filepath=str(path))
    print('Seed asset icon',o.preview.image_size[:])
    s.render.filepath=original
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.camera.data.lens=lens
    s.render.use_overwrite=False
    return path

def standalone(dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    o=branch(s)
    thumbnail(s,o)
    s.render.filepath='//renders/Branch-'
    memo=document('Read me   |   Living ink',BRUSH)
    furnish(s,o,memo)
    print('Active',bpy.context.workspace.name,s.name,o.name,
          'nodes',sum(len(g.nodes) for g in bpy.data.node_groups))
    print('Asset',o.asset_data.description)
    save(dest)

if __name__=='__main__':
    assert bpy.app.background
    filename=sys.argv[-1] if '--' in sys.argv else 'Living-Ink.blend'
    standalone((ROOT/filename).resolve())
