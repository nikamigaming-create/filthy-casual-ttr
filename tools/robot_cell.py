"""Mount the player's actual energy ammunition and add a live number.

The four meshes, materials and texture paths come from the installed game.
No world references, collision, replacement cases or copies of game textures.
"""
from io import BytesIO
from PIL import Image, ImageDraw
from tools.race_payload import MESH, SKINS

MODELS = (r'meshes\weapons\1handpistol\smallenergycell.nif',
          r'meshes\weapons\2handrifle\microfusioncell.nif',
          r'meshes\ammo\eccell.nif',r'meshes\clutter\junk\9voltbattery01.nif')


def atlas(file):
    image = Image.new("RGBA",(256,512),"#101714")
    d = ImageDraw.Draw(image)
    for digit, segments in enumerate((63,6,91,79,102,109,125,7,127,111,63)):
        x,y = 64*(digit%4),96*(digit//4)
        bright = '#ff502c' if digit==10 else '#a9ff64'
        for index, box in enumerate(((9,6,54,17),(47,11,58,46),(47,49,58,84),
                                     (9,78,54,89),(5,49,16,84),(5,11,16,46),(9,42,54,53))):
            a,b,c,e = box
            d.rounded_rectangle((a+x,b+y,c+x,e+y),3,bright if segments & (1<<index) else '#24332a')
    d.rectangle((4,300,120,508),'#58d6ff')
    d.rectangle((132,300,252,508),'#e4ffff')
    image.save(file)


def build(out,N,raws):
    atlas(out/SKINS/'PowerCell.dds')
    data=N.Data(version=0x14020007,user_version=11,user_version_2=34)
    data.header.endian_type=1

    def mount(name):
        obj=N.NiNode()
        obj.name=name.encode()
        obj.flags,obj.scale=14,1
        obj.rotation.set_identity()
        return obj

    root=mount('FCCharger')
    data.roots=[root]
    for index,path in enumerate(MODELS):
        stock=N.Data()
        stock.read(BytesIO(raws[path]))
        body=stock.roots[0]
        if len(body.children)!=1 or not isinstance(body.children[0],N.NiTriBasedGeom):
            raise ValueError("Unexpected ammo geometry "+path)
        position=mount(f'FCStock{index}')
        # Preserve the mesh's own transform and units. The display faces -Y.
        rot=position.rotation
        if index in (1,2):
            rot.m_11=rot.m_33=0
            rot.m_13,rot.m_31=-1,1
            position.translation.z=-3.365
        else:
            rot.m_11=rot.m_22=0
            rot.m_12,rot.m_21=-1,1
            position.translation.z=-4.11 if index==3 else 0
        position.add_child(body.children[0])
        root.add_child(position)

    def shape(name,faces):
        mesh=N.NiTriShape()
        mesh.name=name.encode()
        mesh.flags,mesh.scale=14,1
        mesh.rotation.set_identity()
        a=mesh.data=N.NiTriShapeData()
        a.num_vertices=len(faces)*4
        a.has_vertices=a.has_normals=True
        a.vertices.update_size()
        a.normals.update_size()
        a.num_uv_sets=1
        a.uv_sets.update_size()
        tris=[]
        for j,(points,box) in enumerate(faces):
            base=4*j
            l,t,r,b=box
            for i,((x,z),uv) in enumerate(zip(points,((l,b),(r,b),(r,t),(l,t)))):
                vertex=a.vertices[base+i]
                vertex.x,vertex.y,vertex.z=x,0,z
                a.normals[base+i].y=-1
                tex=a.uv_sets[0][base+i]
                tex.u,tex.v=uv[0]/256,uv[1]/512
            tris.extend(((base,base+1,base+2),(base,base+2,base+3)))
        a.set_triangles(tris)
        a.update_center_radius()
        mesh.update_tangent_space()
        mat=N.NiMaterialProperty()
        mat.alpha=1
        mat.emissive_color.r=mat.emissive_color.g=mat.emissive_color.b=1
        shader=N.BSShaderNoLightingProperty()
        shader.shader_type=33
        shader.shader_flags.sf_z_buffer_test=shader.shader_flags_2.sf_2_z_buffer_write=1
        shader.shader_flags_2.sf_2_no_fade=1
        shader.file_name=b'textures\\FilthyCasual\\Races\\PowerCell.dds'
        shader.falloff_start_opacity=shader.falloff_stop_opacity=1
        mesh.add_property(mat)
        mesh.add_property(shader)
        root.add_child(mesh)

    # Up to ten decimal places covers the full positive inventory counter.
    quad=((-0.50,-.77),(.50,-.77),(.50,.77),(-.50,.77))
    for slot in range(10):
        for digit in range(10):
            x,y=64*(digit%4),96*(digit//4)
            shape(f'FCDigit{slot}{digit}',[(quad,(x+1,y+1,x+63,y+95))])
    shape("FCZero",[(quad,(129,193,191,287))])
    # A narrow transfer spark, running from the cell to the contact point.
    # Its transform is determined by the two tracked hands, never the HMD.
    for n,points in enumerate((((0,0),(-.06,.29),(.045,.43),(-.01,.64),(.058,.81),(0,1)),
                               ((0,0),(.046,.22),(-.019,.4),(.072,.63),(.013,.77),(0,1)))):
        faces=[]
        for (a,b),(c,d) in zip(points,points[1:]):
            width=.014 if n==0 else .008
            faces.append((((a-width,b),(a+width,b),(c+width,d),(c-width,d)),
                          (12+128*n,320,110+128*n,470)))
        shape(f'FCFlow{n}',faces)
    with (out/MESH/'PowerCell.nif').open('wb') as stream:
        data.write(stream)
