"""Photograph the two PIGLO tools using the authored Blender source models.

blender -b --factory-startup -P scripts/render_brush_studio.py
Optional render names after --: brush brush-detail hero hero-mobile
Optional --cleaner path/to/piglo.blend overrides the bundled cleaner.
A standalone checkout can rerender directly from public/models/cleaner.glb.
"""
from pathlib import Path
import argparse
import math
import random
import sys
import bpy
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('shots',nargs='*')
parser.add_argument('--cleaner',type=Path)
parser.add_argument('--draft-dir',type=Path,help='Write half-resolution lighting proofs to this folder')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
output=args.draft_dir or ROOT/'public/images'
output.mkdir(parents=True,exist_ok=True)
requested=set(args.shots or ['brush','brush-detail','hero','hero-mobile'])
unknown=requested-{'brush','brush-detail','hero','hero-mobile'}
if unknown:raise ValueError(f'Unknown shots: {unknown}')
cleaner=args.cleaner or next((p for p in [
    ROOT/'assets/blender/piglo.blend',
    ROOT.parent/'piglo-3d-showcase/assets/blender/piglo.blend',
    ROOT/'public/models/cleaner.glb'] if p.exists()),None)


def aim(obj, point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()


def append_model(path,root_name):
    if not path or not path.exists():raise FileNotFoundError(path)
    if path.suffix.lower()=='.glb':
        bpy.ops.import_scene.gltf(filepath=str(path))
        return bpy.data.objects[root_name]
    scene=bpy.context.scene
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.objects=src.objects
    for obj in dst.objects:
        if obj:scene.collection.objects.link(obj)
    return bpy.data.objects[root_name]


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.samples=16 if args.draft_dir else 56
    s.cycles.adaptive_threshold=.032
    s.cycles.use_denoising=True
    s.cycles.max_bounces=14
    s.cycles.transmission_bounces=12
    s.cycles.device='CPU'
    s.render.image_settings.file_format='WEBP'
    s.render.image_settings.quality=95
    s.render.image_settings.color_mode='RGB'
    s.render.resolution_percentage=50 if args.draft_dir else 100
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new('Ambient skylight')
    w.use_nodes=True
    w.node_tree.nodes['Background'].inputs['Color'].default_value=(.76,.827,.91,1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value=.32
    s.world=w
    return s


def finish(name,rgb,rough=.7,grain=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    nodes=m.node_tree.nodes;links=m.node_tree.links
    p=nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough
    if grain:
        tex=nodes.new('ShaderNodeTexCoord')
        cloud=nodes.new('ShaderNodeTexNoise')
        cloud.inputs['Scale'].default_value=1.25
        cloud.inputs['Detail'].default_value=4
        links.new(tex.outputs['Object'],cloud.inputs['Vector'])
        colors=nodes.new('ShaderNodeValToRGB')
        colors.color_ramp.elements[0].color=tuple(v*.86 for v in rgb)+(1,)
        colors.color_ramp.elements[1].color=tuple(min(1,v*1.09) for v in rgb)+(1,)
        links.new(cloud.outputs['Fac'],colors.inputs[0]);links.new(colors.outputs[0],p.inputs['Base Color'])
        fine=nodes.new('ShaderNodeTexNoise')
        fine.inputs['Scale'].default_value=95
        fine.inputs['Detail'].default_value=2
        links.new(tex.outputs['Object'],fine.inputs['Vector'])
        bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.15
        bump.inputs['Distance'].default_value=grain
        links.new(fine.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs[0],p.inputs['Normal'])
    return m


def box(name,loc,size,mat,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    obj=bpy.context.object;obj.name=name
    for vert in obj.data.vertices:
        for axis in range(3):vert.co[axis]*=size[axis]
    obj.data.materials.append(mat)
    if bevel:
        mod=obj.modifiers.new('Softened edges','BEVEL')
        mod.width=bevel;mod.segments=4
        normals=obj.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return obj


def softbox(name,location,target,energy,size_x,size_y,color):
    lamp=bpy.data.lights.new(name,'AREA');lamp.shape='RECTANGLE'
    lamp.energy=energy;lamp.size=size_x;lamp.size_y=size_y;lamp.color=color
    obj=bpy.data.objects.new(name,lamp)
    bpy.context.scene.collection.objects.link(obj)
    obj.location=location;aim(obj,target)
    return obj


def camera(target, direction, field_width, horiz_shift, fstop=0):
    sc=bpy.context.scene
    if not sc.camera:
        data=bpy.data.cameras.new('Portrait lens')
        sc.camera=bpy.data.objects.new('Studio camera',data)
        sc.collection.objects.link(sc.camera)
    cam=sc.camera
    cam.data.lens=66
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.sensor_width=36
    cam.data.shift_x=horiz_shift
    cam.data.shift_y=0
    cam.location=Vector(target)+Vector(direction).normalized()*(field_width*cam.data.lens/cam.data.sensor_width)
    aim(cam,target)
    cam.data.dof.use_dof=bool(fstop)
    cam.data.dof.focus_distance=(cam.location-Vector(target)).length
    cam.data.dof.aperture_fstop=fstop
    cam.data.dof.aperture_blades=8


def render(name,size):
    if name not in requested:return
    s=bpy.context.scene
    s.render.resolution_x,s.render.resolution_y=size
    s.render.filepath=str(output/(name+'.webp'))
    print('Photographing '+name,flush=True)
    bpy.ops.render.render(write_still=True)


if requested&{'brush','brush-detail'}:
    studio()
    tool=append_model(ROOT/'assets/blender/brush.blend','PIGLO_SMART_BRUSH')
    floor=finish('Warm drawing board',(.66,.624,.545),.83,.006)
    box('Limestone sweep',(0,0,-.135),(100,100,.27),floor)
    axis=Vector((.79,.61,-.014)).normalized()
    local_y=Vector((0,0,-1))
    local_x=local_y.cross(axis).normalized()
    local_y=axis.cross(local_x)
    tool.rotation_euler=Matrix((local_x,local_y,axis)).transposed().to_euler()
    tool.location=Vector((0,0,.208))-axis*3.05
    softbox('North-facing window',(-3,1.6,5),(0,0,0),470,3.7,4.6,(1,.928,.82))
    softbox('Ferrule strip',(1,2.4,3),(-.5,0,0),280,.9,4.2,(.89,.94,1))
    softbox('Front fill',(1,-4,2.5),(0,0,.3),185,4.6,2,(1,.97,.91))
    camera((0,0,.15),(0,-1.05,1.15),6.82,0)
    render('brush',(1320,900))
    point=tool.location+axis*2.57
    camera(point,(.03,-1,1.06),2.96,0,5.6)
    render('brush-detail',(1320,900))

if requested&{'hero','hero-mobile'}:
    studio()
    washer=append_model(cleaner,'PIGLO_ROOT')
    brush=append_model(ROOT/'assets/blender/brush.blend','PIGLO_SMART_BRUSH')
    brush.location=(-1.39,.018,.997)
    brush.rotation_euler=(math.radians(-4),math.radians(13),math.radians(6))
    brush.scale=(.67,.67,.67)
    table=finish('Warm honed limestone',(.588,.539,.456),.72,.009)
    wallmat=finish('Limewashed studio wall',(.548,.491,.409),.92,.022)
    stone=box('Studio worktable',(0,0,-.085),(80,80,.17),table)
    wall=box('Plastered wall',(1.8,4.6,6),(60,.24,12),wallmat)
    wall.rotation_euler[2]=math.radians(-12)
    # A shaded mug with working brushes establishes the atelier in the far distance.
    pottery=finish('Matte artist stoneware',(.501,.451,.366),.65,.007)
    wood=finish('Natural birch handles',(.394,.263,.14),.49,.004)
    offblack=finish('Graphite handles',(.14,.13,.103),.38)
    clay=finish('Stoneware inner shade',(.30,.254,.199),.68)
    mug_location=Vector((4.28,2.15,0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=92,radius=.46,depth=1.12,location=mug_location+Vector((0,0,.56)))
    cup=bpy.context.object;cup.name='Glazed studio pot';cup.data.materials.append(pottery)
    for poly in cup.data.polygons:poly.use_smooth=len(poly.vertices)==4
    mod=cup.modifiers.new('Slip rounded shoulder','BEVEL');mod.width=.045;mod.segments=5
    bpy.ops.mesh.primitive_cylinder_add(vertices=80,radius=.405,depth=.012,location=mug_location+Vector((0,0,1.126)))
    bpy.context.object.data.materials.append(clay)
    rng=random.Random(114)
    for i in range(6):
        length=rng.uniform(1.22,2.02);a=rng.random()*math.tau
        stem=Vector((rng.uniform(-.26,.28),rng.uniform(-.22,.22),1)).normalized()
        origin=mug_location+Vector((.22*math.cos(a),.22*math.sin(a),1.12))
        bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=.039,radius2=.025,
                depth=length,location=origin+stem*length/2)
        obj=bpy.context.object;obj.name=f'Studio tool {i+1}'
        obj.rotation_euler=stem.to_track_quat('Z','Y').to_euler()
        obj.data.materials.append(wood if i%2 else offblack)
    # A deckle-edged paper corner enters from the far right foreground.
    paper=finish('Cotton paper',(.79,.744,.634),.94,.004)
    sheet_origin=Vector((3.15,-.86,.014))
    for n in range(3):
        sheet=box('Cotton study sheet '+str(n),sheet_origin+Vector((n*.035,n*.05,n*.008)),
                  (2.42,1.76,.006),paper,bevel=.002)
        sheet.rotation_euler.z=math.radians(-13+n*2)
    # Tapered, broken pigment marks on the edge of a working colour study.
    colors=[(.32,.175,.089),(.23,.31,.32),(.49,.384,.17)]
    for j,rgb in enumerate(colors):
        m=finish('Watercolour study '+str(j),rgb,.96,.003)
        x,y=2.46+.15*j,-1.0+.22*j
        verts=[]
        for k in range(35):
            t=k/34
            w=.054*math.sin(math.pi*t)**.5*rng.uniform(.80,1.2)
            verts.append((x+.65*t,y+.1*t+w,.043))
            verts.append((x+.65*t,y+.1*t-w,.043))
        me=bpy.data.meshes.new('Dry wash')
        me.from_pydata(verts,[],[(2*k,2*k+1,2*k+3,2*k+2) for k in range(34)])
        ob=bpy.data.objects.new('Study stroke',me);bpy.context.scene.collection.objects.link(ob)
        me.materials.append(m)
    # Warm sun and off-camera mullions cast real architectural shadows on the set.
    sun=bpy.data.lights.new('Late studio sunlight','SUN');sun.energy=2.05
    sun.angle=math.radians(1.55);sun.color=(1,.877,.712)
    key=bpy.data.objects.new('Sun through window',sun);bpy.context.scene.collection.objects.link(key)
    direction=Vector((.83,.57,-1)).normalized()
    key.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    for j,point in enumerate([(2.63,4.45,1.8),(6.3,4.4,1.8)]):
        center=Vector(point)-direction*6
        frame=box('Off-camera window upright '+str(j),center,(.22,.26,12),wood)
        frame.visible_camera=False;frame.visible_glossy=False;frame.visible_transmission=False
    frame=box('Off-camera crossbar',Vector((2.65,4.45,1.25))-direction*6,
              (13,.23,.26),wood)
    frame.rotation_euler[1]=math.radians(-11)
    frame.visible_camera=False;frame.visible_glossy=False;frame.visible_transmission=False
    softbox('Window fill',(-5,-2.1,6),(0,0,1),350,5.5,6,(1,.956,.87))
    softbox('Ferrule and bezel catchlight',(3.2,1.8,6.0),(0,0,1.2),320,3.7,1.1,(.91,.96,1))
    softbox('Window return',(-3,2.1,2.5),(-1,0,1),140,.66,3.8,(.91,.966,1))
    camera((0,0,1.70),(-.55,-1,.41),9.55,-.202,6.0)
    render('hero',(2000,1000))
    camera((-.10,0,1.94),(-.55,-1,.43),5.92,0,6.3)
    render('hero-mobile',(950,950))
