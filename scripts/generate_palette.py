"""Generate the PIGLO Smart Palette and its studio images with Blender 4.3+.

blender --background --factory-startup --python-exit-code 1 --python scripts/generate_palette.py
Dimensions are concept proportions. Studio lights and floor are added after model export.
"""
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, noise

BASE = Path(__file__).resolve().parents[1]
for folder in ("assets/blender", "public/models", "public/images"):
    (BASE / folder).mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
tau = math.tau
pi = math.pi
cos, sin = math.cos, math.sin


def linear(rgb):
    def channel(n):
        n /= 255
        return n / 12.92 if n <= .04045 else ((n+.055)/1.055)**2.4
    return tuple(channel(x) for x in rgb)


def material(name, rgb, roughness, metal=0, coat=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*linear(rgb),1)
    shader = m.node_tree.nodes["Principled BSDF"]
    for key, value in {"Base Color": m.diffuse_color, "Metallic": metal,
                       "Roughness": roughness, "Coat Weight": coat,
                       "Coat Roughness": .19}.items():
        shader.inputs[key].default_value = value
    return m


shell = material("Ivory matte polymer", (232,226,213), .36)
base = material("Stone lower shell", (175,168,154), .4)
rubber = material("Graphite silicone", (75,76,70), .71)
ceramic = material("Porcelain glaze", (248,249,244), .22, coat=.26)
edge = material("Satin aluminum", (193,194,185), .29, .92)
cup_mat = material("Refill cup warm white", (217,215,203), .31)
ink = material("Soft graphite ink", (85,88,82), .47)
screen = material("Smoke glass", (46,53,52), .29, coat=.035)
screen.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.22
symbol = material("Soft white screen type", (212,219,207), .32)

colors = [
    ("Cobalt", (43,77,164)),
    ("Ochre", (205,158,66)),
    ("Clay", (178,99,73)),
    ("Viridian", (51,115,100)),
]


def group(name, parent=None, at=(0,0,0)):
    o = bpy.data.objects.new(name, None)
    scene.collection.objects.link(o)
    o.parent = parent
    o.location = at
    o.empty_display_size = .08
    return o


root = group("PIGLO_Smart_Palette")
root["design_state"] = "Industrial design concept, proportions in relative units"
housing = group("Housing",root)
mixing = group("Glazed_Mixing_Field",root)
memory = group("Color_Memory",root)
cups = group("Refill_Cups",root)


def mesh(name, verts, faces, m, parent, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    o.parent = parent
    if m:
        data.materials.append(m)
    for face in data.polygons:
        face.use_smooth = smooth and len(face.vertices) <= 4
    return o


def loft(name, rows, m, parent, sealed=True):
    n = len(rows[0])
    faces = []
    for j in range(len(rows)-1 if sealed else len(rows)):
        k = (j+1)%len(rows)
        for i in range(n):
            a = (i+1)%n
            faces.append((j*n+i,j*n+a,k*n+a,k*n+i))
    if sealed:
        faces.extend([tuple(reversed(range(n))),tuple((len(rows)-1)*n+i for i in range(n))])
    return mesh(name,[v for row in rows for v in row],faces,m,parent)


def rectangle(w, d, r, z, x, y):
    row = []
    for j, (sx, sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(17):
            angle = (j+i/16)*pi/2
            row.append((x+sx*(w*.5-r)+r*cos(angle), y+sy*(d*.5-r)+r*sin(angle),z))
    return row


def rounded(name, profile, xy, m, parent):
    return loft(name, [rectangle(w,d,r,z,*xy) for w,d,r,z in profile],m,parent)


def turn(name, profile, xy, m, parent, solid=False):
    n = 96
    rows = [[(xy[0]+r*cos(tau*i/n),xy[1]+r*sin(tau*i/n),z) for i in range(n)]
            for r,z in profile]
    return loft(name,rows,m,parent,solid)


def pocket(target, cutter):
    mod = target.modifiers.new("Molded pocket","BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def line(name, paths, thickness, m, parent):
    data = bpy.data.curves.new(name,"CURVE")
    data.dimensions='3D'
    data.bevel_depth=thickness
    data.bevel_resolution=3
    data.use_fill_caps=True
    for path in paths:
        poly = data.splines.new('POLY')
        poly.points.add(len(path)-1)
        for point, coord in zip(poly.points,path):
            point.co=(*coord,1)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.parent=parent
    data.materials.append(m)
    return obj


# Three changes of section form the floating base, the shadow gap and the upper body.
rounded("Lower_plinth",[(4.81,2.73,.43,.059),(4.88,2.8,.46,.075),(5.01,2.93,.48,.147),
    (5.025,2.945,.49,.176)],(0,0),base,housing)
rounded("Parting_seam",[(4.994,2.917,.48,.164),(5.015,2.94,.48,.176),
    (5.017,2.941,.48,.19)],(0,0),rubber,housing)
body=rounded("One_piece_top_shell",[(5.012,2.938,.48,.181),(5.066,2.992,.494,.194),
    (5.123,3.049,.50,.226),(5.155,3.081,.515,.27),(5.158,3.084,.518,.382),
    (5.145,3.071,.512,.422),(5.111,3.037,.498,.458),(5.073,2.999,.484,.48),
    (5.014,2.94,.462,.492)],(0,0),shell,housing)
for x in (-1.75,1.75):
    for y in (-.94,.94):
        rounded("Pad",[(.62,.29,.14,.012),(.67,.34,.165,.03),(.68,.35,.17,.063)],
                (x,y),rubber,housing)

# The glaze has a raised lip and gently curved walls around a flat mixing bed.
tray=(0,-.327)
pocket(body,rounded("Tray_cut",[(4.63,1.82,.31,.30),(4.63,1.82,.31,.64)],tray,None,None))
rounded("Mixing_dish",[(4.49,1.70,.276,.32),(4.58,1.77,.285,.344),
    (4.615,1.804,.301,.442),(4.65,1.842,.311,.472),(4.669,1.86,.317,.488),
    (4.667,1.858,.318,.498),(4.648,1.84,.312,.506),(4.612,1.804,.308,.506),
    (4.58,1.774,.30,.493),(4.545,1.739,.292,.459),(4.475,1.668,.27,.42),
    (4.398,1.593,.26,.398),(4.305,1.50,.239,.387),(4.14,1.34,.222,.384)],tray,ceramic,mixing)

# Each genuinely open socket is wider than its cup. The cup carries its own pigment surface.
def chip_material(name):
    m=material(name,(255,255,255),.63)
    nodes=m.node_tree.nodes
    attr=nodes.new("ShaderNodeVertexColor")
    attr.layer_name="Surface_colour"
    m.node_tree.links.new(attr.outputs["Color"],nodes["Principled BSDF"].inputs["Base Color"])
    return m


def color_vertices(obj, values):
    attr=obj.data.color_attributes.new(name="Surface_colour",type="FLOAT_COLOR",domain="POINT")
    for vertex, color in zip(attr.data, values):
        vertex.color=(*color,1)


def pressed_pigment(name,rgb,parent):
    n=96
    base_rgb=linear(rgb)
    verts=[(0,0,.457)]
    cols=[base_rgb]
    rings=18
    for j in range(1,rings+1):
        radius=.276*j/rings
        for i in range(n):
            a=tau*i/n
            x,y=radius*cos(a),radius*sin(a)
            sample=noise.noise_vector(Vector((x*12,y*12,j*.014)),noise_basis='PERLIN_ORIGINAL')
            bend=sin(a*2+.7)*.32
            ridge=sin(81*radius + bend + .47*sin(a*3))*.0018
            z=.456+.018*(radius/.276)**3 + .0038*sample.x + ridge
            verts.append((x,y,z))
            f=.99+.17*sample.y + .04*cos(radius*82+bend)
            cols.append(tuple(min(1,v*f) for v in base_rgb))
    faces=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for j in range(rings-1):
        for i in range(n):
            start=1+j*n
            k=(i+1)%n
            faces.append((start+i,start+k,start+n+k,start+n+i))
    obj=mesh(name,verts,faces,chip_material(name+"_colour"),parent)
    color_vertices(obj,cols)


for (name,rgb),x in zip(colors,(-1.92,-1.055,-.19,.675)):
    location=(x,1.005)
    pocket(body,turn("Cup_cut",[(.347,.247),(.347,.63)],location,None,None,True))
    turn("Socket_"+name,[(.309,.252),(.342,.255),(.345,.270),(.345,.475),
        (.345,.49),(.341,.494),(.331,.495),(.323,.49),(.322,.28)],location,rubber,housing)
    cup=group("Removable_"+name,cups,(*location,0))
    turn("Cup_"+name,[(.296,.261),(.313,.273),(.321,.455),(.329,.48),
        (.332,.498),(.327,.510),(.314,.516),(.292,.515),(.281,.505),
        (.276,.488),(.274,.336),(.263,.315)],(0,0),cup_mat,cup,True)
    turn("Lip_"+name,[(.292,.512),(.310,.512),(.315,.515),(.314,.518),
        (.310,.519),(.292,.517)],(0,0),edge,cup)
    pressed_pigment("Pressed_"+name,rgb,cup)

# Softly radiused glass panel with four stored colors and a discrete physical save key.
rounded("Memory_gasket",[(.955,.382,.12,.491),(.965,.392,.124,.498),
    (.962,.389,.122,.504)],(1.674,1.01),rubber,memory)
rounded("Memory_display",[(.932,.359,.108,.50),(.94,.367,.11,.509),
    (.928,.355,.106,.515)],(1.674,1.01),screen,memory)
for index,(name,rgb) in enumerate(colors):
    x=1.356+index*.167
    rounded("Stored_"+name,[(.122,.15,.027,.5155),(.124,.152,.028,.517)],
            (x,1.01),material("Memory_"+name,tuple(min(255,int(.74*v+57)) for v in rgb),.24),memory)
x=2.00
turn("Save_key",[(.100,.513),(.102,.518),(.093,.527),(.087,.529)],(x,1.01),edge,memory,True)
line("Save_mark", [[(x-.038,1.01,.531),(x+.038,1.01,.531)],
    [(x,.972,.531),(x,1.048,.531)]],.006,ink,memory)

# A single swept sample of mixed cobalt/viridian is modeled on the mixing field.
# Its changing opacity is represented by substrate/pigment color interpolation on the mesh.
paint=group("Mixed_colour_sample",mixing)
verts=[]; faces=[]; shades=[]
substrate=linear((246,248,243))
pigment=linear((49,119,133))
steps=150; bands=30
for i in range(steps+1):
    t=i/steps
    cx=-1.62+1.66*t
    cy=-.50+.22*sin(pi*t)-.08*sin(tau*t)
    envelope=(.067+.123*sin(pi*max(.001,min(.999,t)))**.62)*(1+.135*sin(4*pi*t))
    for j in range(bands+1):
        across=2*j/bands-1
        bristles=sin(14*pi*across+2*sin(4*t))*.019
        xx=cx+.09*across+.064*across*cos(t*10) + (.032*sin(12*across)+.017*sin(36*across))*(abs(2*t-1)**5)
        yy=cy+across*(envelope+bristles*.4)
        wav=noise.noise(Vector((xx*6,yy*20,1.3)))
        coverage=(.43+.47*(1-.69*t)+.13*wav+.10*cos(22*across+8*t))
        coverage*=min(1,(1-abs(across))**.36*2+.035)
        coverage*=min(1,t*34+.38,(1-t)*12+.07)
        mix=tuple(s**(1-coverage)*v**coverage for s,v in zip(substrate,pigment))
        shades.append(mix)
        verts.append((xx,yy,.385+.0016*coverage))
        if i and j:
            k=i*(bands+1)+j
            faces.append((k-bands-2,k-bands-1,k,k-1))
wash=mesh("Two_pigment_wash",verts,faces,chip_material("Mixed_sample_pigment"),paint)
color_vertices(wash,shades)

# The same geometric PIGLO wordmark is tampo-printed on the front lip.
def arc(cx,cy,rx,ry,a,b,n=18):
    return [(cx+rx*cos(a+(b-a)*i/n),cy+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]
letters=[
    [(0,0),(0,.71)]+arc(.11,.71,.11,.29,pi,pi/2,7)+[(.53,1)]+
        arc(.53,.76,.24,.24,pi/2,-pi/2,16)+[(.22,.52)],
    [(0,0),(0,1)],
    [(.84,.88)]+arc(.61,.75,.27,.25,pi/6,pi/2,6)+[(.28,1)]+
        arc(.28,.72,.28,.28,pi/2,pi,8)+[(0,.29)]+arc(.28,.29,.28,.29,pi,3*pi/2,8)+
        [(.61,0)]+arc(.61,.25,.25,.25,-pi/2,0,8)+[(.86,.50),(.48,.50)],
    [(0,1),(0,.24)]+arc(.24,.24,.24,.24,pi,3*pi/2,8)+[(.74,0)],
    arc(.29,.71,.29,.29,pi,pi/2,8)+[(.58,1)]+arc(.58,.71,.29,.29,pi/2,0,8)+
        [(.87,.29)]+arc(.58,.29,.29,.29,0,-pi/2,8)+[(.29,0)]+arc(.29,.29,.29,.29,-pi/2,-pi,8)+[(0,.71)]]
paths=[]
for offset, points in zip((0,1.07,1.39,2.55,3.53),letters):
    paths.append([(-.291+.134*(offset+x),-1.426+.134*y,.494) for x,y in points])
line("PIGLO_wordmark",paths,.0095,ink,housing)

# Save a clean native scene that opens on the product.
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        view=area.spaces.active
        view.region_3d.view_rotation=Vector((3,5,-6.5)).to_track_quat('-Z','Y')
        view.region_3d.view_distance=6.7
        view.region_3d.view_location=(0,0,.22)
        view.shading.color_type='MATERIAL'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'assets/blender/palette.blend'))
bpy.ops.export_scene.gltf(filepath=str(BASE/'public/models/palette.glb'),export_format='GLB',
    export_apply=True,export_yup=True,export_extras=True,export_animations=False,
    export_cameras=False,export_lights=False)


def aim(o,focus):
    o.rotation_euler=(Vector(focus)-o.location).to_track_quat('-Z','Y').to_euler()


def light(name,coords,focus,strength,width,height,color):
    data=bpy.data.lights.new(name,"AREA")
    data.energy,data.shape=strength,"RECTANGLE"
    data.size,data.size_y,data.color=width,height,color
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=coords
    aim(obj,focus)


scene.render.engine="CYCLES"
scene.cycles.samples=60
scene.cycles.adaptive_threshold=.028
scene.cycles.use_denoising=True
# CPU rendering keeps the standalone script portable across studio machines.
scene.cycles.device='CPU'
scene.cycles.denoising_use_gpu=False
scene.world=bpy.data.worlds.new("Studio world")
scene.world.use_nodes=True
sky=scene.world.node_tree.nodes["Background"]
sky.inputs[0].default_value=(.84,.87,.93,1)
sky.inputs[1].default_value=.45
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.image_settings.file_format="WEBP"
scene.render.image_settings.quality=94
scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,.011))
floor=bpy.context.object
floor.name="Studio sweep"
floor.data.materials.append(material("Soft putty sweep",(203,199,189),.92))
light("Window",(-4,1.9,7),(0,0,0),700,3.4,4,(1,.96,.89))
light("Fill",(3,-3.5,5),(0,0,.24),230,4,4.5,(.87,.94,1))
light("Rim strip",(3,4.8,3.8),(0,0,.2),375,3.8,1.5,(1,.97,.92))
camera_data=bpy.data.cameras.new("Palette studio lens")
camera=bpy.data.objects.new("Camera",camera_data)
scene.collection.objects.link(camera)
scene.camera=camera


def photograph(name,target,angle,width,dims):
    camera_data.lens=72
    camera_data.sensor_fit="HORIZONTAL"
    target=Vector(target)
    camera.location=target+Vector(angle).normalized()*(width*camera_data.lens/36)
    aim(camera,target)
    scene.render.resolution_x,scene.render.resolution_y=dims
    scene.render.filepath=str(BASE/'public/images'/name)
    bpy.ops.render.render(write_still=True)


photograph("palette.webp",(0,0,.21),(-.40,-1,1.17),6.65,(1440,1080))
photograph("palette-detail.webp",(.64,.67,.44),(.45,-.8,1.08),3.77,(1440,960))
