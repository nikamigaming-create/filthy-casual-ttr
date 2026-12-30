"""Rebuild geometric normals/tangents after authored face or UV changes."""
import math

def rebuild_surface(shape):
 data=shape.data
 normals=[[0.,0.,0.] for _ in data.vertices]
 for tri in data.get_triangles():
  a,b,c=[data.vertices[i] for i in tri]
  u=(b.x-a.x,b.y-a.y,b.z-a.z);v=(c.x-a.x,c.y-a.y,c.z-a.z)
  n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
  for i in tri:
   for j in range(3):normals[i][j]+=n[j]
 for target,n in zip(data.normals,normals):
  length=math.sqrt(sum(v*v for v in n))
  if length<1e-8:raise ValueError('Degenerate book surface')
  target.x,target.y,target.z=(v/length for v in n)
 shape.update_tangent_space()
