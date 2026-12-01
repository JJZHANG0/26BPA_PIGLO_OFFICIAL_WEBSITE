"""Create the editable PIGLO Smart Brush concept and its self-contained GLB.

Run with Blender 4.3 or newer in background mode. All dimensions are relative.
The natural tip is at Z = 0; the handle extends along positive Z.
"""
from pathlib import Path
import math
import random

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
TAU = math.tau
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def linear(x):
    x=x/255
    return ((x+.055)/1.055)**2.4 if x>.04045 else x/12.92


def material(name, color, roughness, metal=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    rgb=tuple(linear(k) for k in color)
    m.diffuse_color=(*rgb,1)
    p=m.node_tree.nodes['Principled BSDF']
    for key,value in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',roughness)]:
        p.inputs[key].default_value=value
    return m


ivory=material('Warm_ivory_satin',(226,218,201),.34)
metal=material('Spun_aluminum',(192,187,176),.245,.92)
lip=material('Polished_ferrule_edges',(218,214,203),.18,.95)
rubber=material('Soft_pressure_collar',(153,145,129),.55)
graphite=material('Laser_etched_graphite',(84,82,73),.43)
cue=material('Ice_blue_pressure_cue',(146,199,208),.26)
cue.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(.16,.42,.45,1)
cue.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.24
hair=material('Natural_ochre_fibres',(187,120,65),.48)
hair_shader=hair.node_tree.nodes['Principled BSDF']
hair_shader.inputs['Sheen Weight'].default_value=.15
col=hair.node_tree.nodes.new('ShaderNodeVertexColor')
col.layer_name='Fibre_colour'
hair.node_tree.links.new(col.outputs['Color'],hair_shader.inputs['Base Color'])


def group(name,parent=None):
    obj=bpy.data.objects.new(name,None)
    scene.collection.objects.link(obj)
    obj.parent=parent
    obj.empty_display_size=.06
    return obj


def mesh(name, verts, faces, mat, parent):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.parent=parent
    data.materials.append(mat)
    for poly in data.polygons:
        poly.use_smooth=True
    return obj


def turned(name, profiles, mat, parent, grooves=0, groove_depth=0):
    # Profiles along the tool axis, including gradual transitions from round to oval.
    n=384 if grooves else 112
    verts=[]
    for z,rx,ry in profiles:
        for i in range(n):
            a=TAU*i/n
            mod=1+groove_depth*math.cos(grooves*a)
            verts.append((rx*mod*math.cos(a),ry*mod*math.sin(a),z))
    faces=[tuple(range(n-1,-1,-1))]
    for j in range(len(profiles)-1):
        for i in range(n):
            a=j*n+i
            b=j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    last=n*(len(profiles)-1)
    faces.append(tuple(last+i for i in range(n)))
    return mesh(name,verts,faces,mat,parent)


root=group('PIGLO_SMART_BRUSH')
root['design_status']='Physical interaction concept; relative dimensions'
bristles=group('Bristle_head',root)
ferrule=group('Aluminum_ferrule',root)
handle=group('Oval_handle',root)
control=group('Tactile_controls',root)
# The body tapers to a narrow, domed butt and a more generous oval gripping section.
turned('Ivory_barrel',[(1.97,.136,.118),(2.01,.146,.128),(2.08,.152,.133),
       (2.30,.171,.151),(2.51,.183,.158),(2.72,.189,.161),(3.06,.193,.162),
       (3.39,.190,.161),(4.1,.174,.151),(4.9,.155,.139),(5.65,.13,.122),
       (5.98,.105,.098),(6.10,.078,.076),(6.155,.04,.039),(6.169,.012,.012)],ivory,handle)
turned('Ferrule_shell',[(1.036,.243,.111),(1.044,.251,.121),(1.057,.254,.122),
       (1.077,.251,.12),(1.25,.247,.123),(1.48,.221,.129),(1.67,.192,.134),
       (1.865,.154,.132),(1.92,.149,.13),(2.047,.149,.131),
       (2.055,.146,.129)],metal,ferrule)
for name,z,rx,ry in [('Rolled_lip',1.055,.254,.123),('Lower_crimp',1.85,.157,.136),
                    ('Upper_crimp',1.91,.153,.134),('Ferrule_shoulder',2.032,.153,.134)]:
    turned(name,[(z-.009,rx-.003,ry-.002),(z-.005,rx,ry),
           (z+.005,rx,ry),(z+.009,rx-.003,ry-.002)],lip,ferrule)
# A short ribbed elastomer ring and local illuminated slit support tactile inspection.
turned('Pressure_collar',[(2.32,.173,.154),(2.327,.179,.158),(2.343,.18,.159),
       (2.425,.185,.162),(2.446,.184,.161),(2.451,.18,.158)],rubber,control,96,.012)
turned('Cue_ring',[(2.450,.18,.157),(2.454,.184,.161),(2.463,.184,.161),
       (2.468,.18,.158)],cue,control)
# Flush oblong rocker with a dark hairline around its perimeter.
def rocker(name, width, height, depth, inset, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=24,location=(0,-inset,2.92))
    obj=bpy.context.object;obj.name=name;obj.parent=control
    obj.scale=(width,depth,height)
    obj.data.materials.append(mat)
    for f in obj.data.polygons:f.use_smooth=True
    return obj
rocker('Rocker_recess',.092,.197,.034,.144,graphite)
rocker('Pressure_selector',.083,.18,.029,.155,metal)
for i in range(3):
    obj=rocker(f'Selector_raised_mark_{i+1}',.041-.003*abs(1-i),.006,.004,.182,lip)
    obj.location.z=2.915+.037*(i-1)

# Follow the light curvature of the front surface with a compact physical wordmark.
txt=bpy.data.curves.new('Brush wordmark outlines','FONT')
txt.body='P I G L O'
txt.align_x='CENTER'
txt.align_y='CENTER'
txt.size=.091
txt.extrude=.00055
txt.bevel_depth=.00018
stamp=bpy.data.objects.new('PIGLO_handle_mark',txt)
scene.collection.objects.link(stamp);stamp.parent=handle
stamp.rotation_euler=(math.pi/2,-math.pi/2,0)
stamp.location=(0,-.161,3.43)
txt.materials.append(graphite)

# Each filament has its own root position, taper, length, curvature and colour.
# Vertex colours preserve the root-to-tip variation in the portable GLB.
rng=random.Random(42)
verts,faces,colours=[],[],[]
sides,stations=5,11
for strand in range(1380):
    a=rng.random()*TAU
    r=math.sqrt(rng.random())
    u,v=r*math.cos(a),r*math.sin(a)
    rootx,rooty=.24*u,.111*v
    tip_z=max(0,.037+.218*abs(u)**2.35+.071*abs(v)**2+rng.gauss(0,.029))
    variation=rng.uniform(-20,18)
    drift=rng.uniform(-.012,.012)
    thickness=rng.uniform(.0042,.008)
    phase=rng.uniform(0,TAU)
    index=len(verts)
    for j in range(stations):
        t=j/(stations-1)
        z=1.092+(tip_z-1.092)*t
        x=rootx*(1+.23*math.sin(math.pi*t)-.64*t**2)-.029*t*t+drift*math.sin(math.pi*t)
        y=rooty*(1+.21*math.sin(math.pi*t)-.68*t**1.7)+drift*t*.75
        rad=thickness*(1-.88*t**2.75)
        base=(166+variation,108+variation*.74,62+variation*.5)
        mid=(211+variation,151+variation*.8,91+variation*.65)
        tip=(118+variation,75+variation*.72,43+variation*.48)
        first,second,ratio=(base,mid,t/.56) if t<.56 else (mid,tip,(t-.56)/.44)
        color=tuple(linear(first[k]+(second[k]-first[k])*ratio) for k in range(3))
        for k in range(sides):
            angle=phase+TAU*k/sides
            verts.append((x+rad*math.cos(angle),y+rad*math.sin(angle),z))
            colours.append((*color,1))
    for j in range(stations-1):
        for k in range(sides):
            i=index+j*sides+k; other=index+j*sides+(k+1)%sides
            faces.append((i,i+sides,other+sides,other))
    faces.append(tuple(index+k for k in range(sides)))
    faces.append(tuple(index+(stations-1)*sides+k for k in reversed(range(sides))))
fibres=mesh('Individual_mixed_bristles',verts,faces,hair,bristles)
layer=fibres.data.color_attributes.new(name='Fibre_colour',type='BYTE_COLOR',domain='POINT')
for item,rgba in zip(layer.data,colours):item.color=rgba

scene.world=bpy.data.worlds.new('Soft studio ambient')
scene.world.color=(.3,.3,.3)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_location=(0,0,3.05)
        space.region_3d.view_distance=8.0
        space.region_3d.view_rotation=Vector((0,1,-.1)).to_track_quat('-Z','Y')
        space.shading.color_type='MATERIAL'
bpy.context.preferences.filepaths.save_version=0
for folder in ('assets/blender','public/models'):
    (ROOT/folder).mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'assets/blender/brush.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/'public/models/brush.glb'),export_format='GLB',
    export_extras=True,export_yup=True,export_apply=True,export_animations=False)
