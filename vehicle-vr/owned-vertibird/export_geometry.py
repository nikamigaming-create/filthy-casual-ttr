import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'work/vertibird/fo4'
sys.path.insert(0,str(ROOT/'tools/io_scene_nifly'))
from pyn.pynifly import NifFile
n=NifFile(str(ROOT/'Data/meshes/vehicles/vertibird/vertibird01.nif'),materialsRoot=str(ROOT/'Data'))
meshes=[]
for s in n.shapes:
 t=s.global_transform;r=t.rotation
 def vec(v,position=True):
  p=[sum(r[i][j]*v[j] for j in range(3))*(t.scale if position else 1)+(t.translation[i] if position else 0) for i in range(3)]
  return [p[1],-p[0],p[2]]
 meshes.append({'name':s.name,'vertices':[vec(v) for v in s.verts],'normals':[vec(v,False) for v in s.normals],'uvs':s.uvs,'triangles':s.tris,'colors':s.colors,'textures':dict(s.textures),'shader':s.shader.name,'alpha':s.shader.properties.Alpha,'flags1':s.shader.properties.Shader_Flags_1,'flags2':s.shader.properties.Shader_Flags_2})
(ROOT/'geometry.json').write_text(json.dumps({'meshes':meshes},separators=(',',':')))
print([(m['name'],m['textures']) for m in meshes])

