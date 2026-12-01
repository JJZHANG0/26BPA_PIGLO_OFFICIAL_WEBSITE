"""Generate the unitless Smart Board concept, its editable scene and its studio photographs.

blender -b --factory-startup --python scripts/generate_board.py
Append -- model to skip studio photos, or -- board / -- board-detail for one photo.
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
WANTED = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else set()
for target in ("public/models", "assets/blender", "public/images"):
    (ROOT / target).mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
bpy.context.preferences.filepaths.save_version = 0
rng = random.Random(58)
TAU = math.tau


def material(name, hex_color, roughness=.5, metal=0, emission=0):
    rgb = [int(hex_color[i:i+2], 16)/255 for i in (0,2,4)]
    rgb = [x / 12.92 if x <= .04045 else ((x + .055)/1.055)**2.4 for x in rgb]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb,1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = roughness
    if emission:
        p.inputs["Emission Color"].default_value = (*rgb,1)
        p.inputs["Emission Strength"].default_value = emission
    m.diffuse_color = (*rgb,1)
    return m


def group(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def surface(obj, mat, parent):
    obj.parent = parent
    obj.data.materials.append(mat)
    return obj


def rounded(name, w, h, radius, levels, mat, parent, center=(0,0)):
    """A continuous perimeter and cross-section give separate plan and edge radii."""
    vertices, faces = [], []
    for inset,z in levels:
        r = max(.001,radius-inset)
        for corner in range(4):
            for i in range(19):
                a = (corner+i/18)*math.pi/2
                x = (w/2-radius)*(1 if corner in (0,3) else -1)
                y = (h/2-radius)*(1 if corner in (0,1) else -1)
                vertices.append((center[0]+x+math.cos(a)*r,center[1]+y+math.sin(a)*r,z))
    n=76
    faces.append(tuple(reversed(range(n))))
    for row in range(len(levels)-1):
        for j in range(n):
            start=row*n+j
            nxt=row*n+(j+1)%n
            faces.append((start,nxt,nxt+n,start+n))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    for f in list(data.polygons)[1:-1]:
        f.use_smooth=True
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    return surface(obj,mat,parent)


def plate(name,w,h,r,z,thickness,edge,mat,parent,center=(0,0)):
    levels=[(edge,z),(.33*edge,z+.16*edge),(0,z+edge),
            (0,z+thickness-edge),(.33*edge,z+thickness-.16*edge),(edge,z+thickness)]
    return rounded(name,w,h,r,levels,mat,parent,center)


def paths(name, lines, radius, mat, parent, resolution=2):
    data=bpy.data.curves.new(name,"CURVE")
    data.dimensions='3D'
    data.resolution_u=2
    data.bevel_depth=radius
    data.bevel_resolution=resolution
    data.use_fill_caps=True
    for points in lines:
        line=data.splines.new('POLY')
        line.points.add(len(points)-1)
        for point,xyz in zip(line.points,points):
            point.co=(*xyz,1)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    return surface(obj,mat,parent)


def turn(name,profile,mat,parent,pos=(0,0,0),segments=80):
    vertices=[(rad*math.cos(i*TAU/segments),rad*math.sin(i*TAU/segments),z)
              for rad,z in profile for i in range(segments)]
    faces=[]
    for ring in range(len(profile)-1):
        for i in range(segments):
            j=(i+1)%segments
            faces.append((ring*segments+i,ring*segments+j,(ring+1)*segments+j,(ring+1)*segments+i))
    faces.extend((tuple(reversed(range(segments))),tuple(range(len(vertices)-segments,len(vertices)))))
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    for poly in list(data.polygons)[:-2]:
        poly.use_smooth=True
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=pos
    return surface(obj,mat,parent)


def text_obj(name,body,size,loc,mat,parent,font=None,space=1):
    data=bpy.data.curves.new(name,'FONT')
    data.body=body
    data.size=size
    data.space_character=space
    data.resolution_u=10
    if font and Path(font).exists():
        data.font=bpy.data.fonts.load(font,check_existing=True)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=loc
    surface(obj,mat,parent)
    # Save the lettering as editable outlines, independent of installed font files.
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='CURVE')
    return bpy.context.object


ivory=material("Warm ivory anodized aluminum","e2ded3",.34,.63)
graphite=material("Graphite anodized aluminum","393d3b",.31,.74)
edge=material("Diamond cut aluminum","b7b7ae",.215,.95)
rail_m=material("Bead blasted aluminum","a5a59e",.38,.88)
diffuser=material("Opal tracing diffuser","faf7ef",.43,emission=.16)
lightline=material("Opal edge light","fff4df",.28,emission=.73)
soft=material("Graphite silicone","292c2b",.66)
paper=material("Drawing paper","f3efe4",.91)
leafshade=material("Graphite 2B","777269",.83)
outline=material("Graphite HB","8b8376",.86)
hatch=material("Graphite H","a89f8d",.93)
ghost=material("Construction lines","c8c0ae",.95)
logo=material("Graphite wordmark","50544e",.69)
pencilMat=material("Lacquered charcoal pencil","42483f",.4)
cedar=material("Exposed cedar","c7a478",.65)
root=group("PIGLO_Smart_Board")
root["design_status"]="Concept study for a physical edge-lit drawing board, unitless relative geometry."
board=group("Board_assembly",root)
board.rotation_euler.x=math.radians(24)
board.location.z=1.036
base=group("Chassis",board)
stage=group("Tracing_surface",board)
rail=group("Magnetic_paper_rail",board)
control=group("Dimmer",board)
stand=group("Folding_stand",root)
art=group("Original_graphite_study",board)
pencil=group("Graphite_pencil",board)

plate("Lower_anodized_shell",6.68,4.52,.295,-.115,.142,.048,graphite,base)
plate("Precision_parting_line",6.65,4.50,.28,.008,.055,.022,soft,base)
plate("Ivory_upper_deck",6.69,4.51,.29,.054,.176,.044,ivory,base)
plate("Light_table_reveal",5.91,3.845,.131,.226,.012,.004,graphite,stage,(-.145,.065))
plate("Diffuser_edge",5.882,3.812,.121,.235,.013,.003,lightline,stage,(-.145,.065))
plate("Matte_tracing_face",5.85,3.782,.107,.246,.014,.004,diffuser,stage,(-.145,.065))
# The free paper corner lifts slightly above the light table.
# A regular grid preserves the gently rolled lip as geometry in the GLB.
paper_verts, paper_faces = [], []
columns, rows = 61, 39
for j in range(rows):
    v=j/(rows-1)
    for i in range(columns):
        u=i/(columns-1)
        curl=max(0,1-((1-u)*5.4+v*3.41)/.73)**2.15
        paper_verts.append((-.21+(u-.5)*5.4-.035*curl,.088+(v-.5)*3.41+.034*curl,.272+.105*curl))
        if i and j:
            k=j*columns+i
            paper_faces.append((k-columns-1,k-columns,k,k-1))
paper_mesh=bpy.data.meshes.new("Curl at free paper corner")
paper_mesh.from_pydata(paper_verts,[],paper_faces)
paper_mesh.update()
for face in paper_mesh.polygons:face.use_smooth=True
page=bpy.data.objects.new("Paper_top_sheet",paper_mesh)
scene.collection.objects.link(page)
surface(page,paper,art)
mod=page.modifiers.new("Paper edge","SOLIDIFY")
mod.thickness=.006
# Subtle stacked leaf edges make the instrument and removable paper distinct.
for i in range(2):
    plate("Paper_edge_%d"%i,5.40,3.41,.018,.259+i*.002,.003,.001,paper,art,(-.21+i*.004,.08+i*.003))

plate("Rail_elastomer_foot",5.66,.22,.095,.270,.046,.018,soft,rail,(-.17,1.778))
plate("Magnet_rail_body",5.70,.215,.106,.300,.107,.032,rail_m,rail,(-.17,1.778))
plate("Rail_polished_spine",5.39,.014,.006,.399,.009,.003,edge,rail,(-.17,1.812))
for x in (-2.84,2.5):
    plate("Rail_end_inlay",.024,.170,.008,.399,.008,.002,graphite,rail,(x,1.778))

# A low profile knurled dimmer occupies the lower-right bezel.
cx,cy=3.017,-1.74
turn("Dimmer_socket",[(.161,.224),(.176,.230),(.176,.248),(.163,.255)],graphite,control,(cx,cy,0))
turn("Light_witness",[(.155,.247),(.161,.251),(.161,.260),(.154,.261)],lightline,control,(cx,cy,0))
turn("Knurled_dimmer",[(.14,.252),(.148,.264),(.150,.314),(.148,.330),(.137,.336)],rail_m,control,(cx,cy,0))
ticks=[]
for i in range(88):
    a=i*TAU/88
    ticks.append([(cx+.15*math.cos(a),cy+.15*math.sin(a),z) for z in (.268,.315)])
paths("Fine_dimmer_serrations",ticks,.00195,edge,control,1)
paths("Dimmer_indicator",[[(cx-.019,cy+.08,.3368),(cx-.029,cy+.118,.3368)]],.007,graphite,control)
marks=[]
for i in range(11):
    a=(.1+i*.08)*math.pi
    marks.append([(cx+r*math.cos(a),cy+r*math.sin(a),.232) for r in (.192,.22 if i%5==0 else .207)])
paths("Brightness_scale",marks,.0037,logo,control,1)
text_obj("PIGLO_mark","PIGLO",.167,(-2.90,-2.104,.231),logo,base,
         "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",1.22)

# A full-size graphite pencil rests in discrete holders on the narrow accessory ledge.
pencil.location=(2.968,.23,.338)
pencil.rotation_euler.x=-math.pi/2
turn("Pencil_hexagonal_barrel",[(.074,-1.15),(.078,-1.13),(.078,1.13),(.074,1.15)],pencilMat,pencil,segments=6)
turn("Pencil_sharpened_cedar",[(.012,-1.46),(.077,-1.13)],cedar,pencil,segments=6)
turn("Pencil_lead",[(.001,-1.515),(.015,-1.445)],graphite,pencil,segments=24)
turn("Pencil_end_band",[(.078,1.001),(.078,1.034)],rail_m,pencil,segments=6)
for y in (-.52,1.0):
    plate("Pencil_saddle",.235,.129,.04,.229,.046,.014,soft,base,(2.968,y))

# Eucalyptus/olive botanical study, built from editable graphite strokes on the paper.
# A quadratic spine, paired curved margins, secondary veins and directional hatching
# describe each leaf in perspective without relying on an external illustration.
strokes=[[],[],[],[]]
def stroke(level,xy):
    strokes[level].append([(x,y,.2746 + .0005*(3-level)) for x,y in xy])
def quadratic(a,b,c,n=22):
    return [tuple((1-t)**2*a[j]+2*t*(1-t)*b[j]+t*t*c[j] for j in (0,1)) for t in (i/n for i in range(n+1))]
def twig(a,b,c,thick=False):
    line=quadratic(a,b,c)
    stroke(0,line)
    if thick:
        stroke(2,[(x-.013*(1-i/(len(line)-1)),y+.013*(1-i/(len(line)-1))) for i,(x,y) in enumerate(line)])
def leaf(start,end,width,bend=0):
    ax,ay=start; bx,by=end
    dx,dy=bx-ax,by-ay
    length=math.hypot(dx,dy); nx,ny=-dy/length,dx/length
    phase=rng.random()*TAU
    def pt(t,s):
        wave=math.sin(math.pi*t)
        drift=wave*bend
        outline_w=width*wave**.84*(1+.13*math.sin(t*5+phase))
        return (ax+t*dx+nx*(drift+s*outline_w),ay+t*dy+ny*(drift+s*outline_w))
    stroke(1,[pt(i/28,1) for i in range(29)]+[pt(i/28,-1) for i in reversed(range(28))])
    stroke(0,[pt(i/22,0) for i in range(23)])
    for side in (-1,1):
        for i in range(1,15):
            t=i/17; end=min(.985,t+.12+rng.uniform(-.027,.024))
            strength=rng.uniform(.73,.99)
            stroke(2 if i%2 else 3,[pt(t+(end-t)*f,(f**.83)*side*strength) for f in (0,.33,.66,1)])
        for i in range(7,30):
            t=i/36
            stroke(3,[pt(t,-.97),pt(t+.015,-.76),pt(t+.033,-.59)])
twig((-2.15,-1.09),(-.56,-.14),(1.52,.97),True)
twig((-1.38,-.61),(-1.28,-.15),(-1.22,.35),True)
twig((-.87,-.31),(-.62,.17),(-.59,.62),True)
twig((-.25,.01),(.03,-.16),(.48,-.27))
twig((.28,.31),(.46,.66),(.46,.9))
twig((.74,.55),(1.11,.46),(1.48,.46))
for args in [
    ((-1.25,.10),(-1.78,.82),.095,-.044),((-1.23,.29),(-1.11,1.24),.13,.053),
    ((-1.52,-.72),(-2.43,-.32),.112,.075),((-1.20,-.53),(-.93,-1.16),.099,-.082),
    ((-.67,.27),(-.99,1.07),.13,-.067),((-.60,.55),(-.28,1.34),.104,.058),
    ((-.51,-.13),(-.10,-.85),.12,.061),((.01,-.13),(.79,-.70),.126,-.052),
    ((.33,-.22),(1.25,-.29),.11,-.034),((.43,.68),(.13,1.43),.113,-.025),
    ((.45,.83),(.93,1.47),.092,.027),((1.04,.48),(1.81,.11),.105,-.032),
    ((1.40,.46),(2.16,.57),.093,.019),((.97,.68),(1.22,1.46),.104,.07),
    ((1.46,.936),(2.15,1.26),.083,-.038)]:
    leaf(*args)
for name,lines,r,mat in zip(("Dark_stems","Leaf_margins","Secondary_veins","Fine_hatching"),strokes,
                             (.0064,.0053,.0031,.0022),(leafshade,outline,hatch,ghost)):
    paths(name,lines,r,mat,art,1)
text_obj("Pencil_inscription","Olea europaea",.139,(.03,-1.24,.275),outline,art,
         "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf",1.03)

# Hinges are on the rear face; both arms join a silicone-shod folding foot.
bpy.context.view_layer.update()
for x in (-2.42,2.42):
    pivot=board.matrix_world @ Vector((x,.91,-.102))
    foot=Vector((x,1.64,.075))
    paths("Foldout_support",[[tuple(pivot.lerp(foot,t)) for t in (0,.03,.97,1)]],.066,graphite,stand,4)
    pin=turn("Hinge_pin",[(.103,-.092),(.113,-.075),(.113,.074),(.105,.089)],rail_m,stand,tuple(pivot),60)
    pin.rotation_euler.y=math.pi/2
paths("Crossbar",[[(-2.42,1.64,.075),(2.42,1.64,.075)]],.065,graphite,stand,4)
for x in (-2.22,2.22):
    plate("Stand_grip",.65,.24,.088,.001,.108,.027,soft,stand,(x,1.64))
# Feet on the low front lip give the angled working surface a stable contact line.
for x in (-2.53,2.53):
    plate("Front_rest",.58,.26,.094,.003,.10,.025,soft,stand,(x,-1.94))

# Keep the hierarchical GLB independent of studio objects.
bpy.ops.object.select_all(action='DESELECT')
for obj in [root,*root.children_recursive]:
    obj.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.gltf(filepath=str(ROOT/"public/models/board.glb"),export_format='GLB',
                          use_selection=True,export_apply=True,export_yup=True,export_extras=True,
                          export_cameras=False,export_lights=False)
for font in list(bpy.data.fonts):
    if font.filepath and not font.users:
        bpy.data.fonts.remove(font)
scene.world=bpy.data.worlds.new("Daylight")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.84,.86,.90,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=.39
floor_mat=material("Warm studio sweep","beb8ad",.79)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
floor=bpy.context.object
floor.name="Studio sweep"
floor.data.materials.append(floor_mat)
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,pos,size,size_y,power,color):
    d=bpy.data.lights.new(name,'AREA')
    d.shape='RECTANGLE'; d.size=size; d.size_y=size_y; d.energy=power; d.color=color
    o=bpy.data.objects.new(name,d)
    scene.collection.objects.link(o);o.location=pos;aim(o,(0,0,.5))
lamp("Key softbox",(-3.8,-3.9,8),5,4,840,(1,.955,.89))
lamp("Long edge reflector",(4.8,3.7,6),1.4,6.4,640,(.91,.95,1))
lamp("Front fill",(0,-4.5,3),3.7,4.0,125,(1,.99,.94))
camera=bpy.data.objects.new("Studio camera",bpy.data.cameras.new("Studio lens"))
scene.collection.objects.link(camera);scene.camera=camera
scene.render.resolution_percentage=100
scene.cycles.samples=28
scene.cycles.adaptive_threshold=.036
scene.cycles.use_denoising=True
scene.cycles.device='CPU'
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.render.image_settings.file_format='WEBP'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.quality=94
def frame(target,angle,width,w,h):
    target=Vector(target)
    camera.data.lens=69
    camera.data.sensor_fit='HORIZONTAL'
    camera.location=target+Vector(angle).normalized()*width*camera.data.lens/36
    aim(camera,target)
    scene.render.resolution_x,scene.render.resolution_y=w,h
frame((0,-.06,.995),(.39,-1,.87),8.43,1200,900)
bpy.ops.object.select_all(action='DESELECT')
root.select_set(True)
bpy.context.view_layer.objects.active=root
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"assets/blender/board.blend"))
for name in ('board','board-detail'):
    if WANTED and name not in WANTED:continue
    if name=='board-detail':
        frame(board.matrix_world @ Vector((2.65,-1.51,.27)),(.46,-.92,.73),2.46,1200,750)
    scene.render.filepath=str(ROOT/"public/images"/(name+'.webp'))
    bpy.ops.render.render(write_still=True)
