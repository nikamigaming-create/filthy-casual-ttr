"""Bounded private animation review, not an in-game capture."""
import bpy,numpy as np,json,subprocess
from pathlib import Path
from mathutils import Vector
W=Path(r'D:\code\ttwvr-seated-controls\work\pool-animation')
bpy.ops.wm.open_mainfile(filepath=str(W/'sunny-stroke-study.blend'))
meta=json.loads((W/'motion-mesh.json').read_text());data=np.load(W/'motion-mesh.npz')
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
scene.display.shading.cavity_type='BOTH';scene.display.shading.background_type='WORLD';scene.world.color=(.08,.08,.08)
scene.render.resolution_x=960;scene.render.resolution_y=720;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(W/'motion-frame.png')
cam=scene.camera;cue=bpy.data.objects['Cue'];ball=bpy.data.objects.get('Sphere');axis=Vector((0,1,-meta['slope'])).normalized();cue.rotation_euler=axis.to_track_quat('X','Z').to_euler()
ff=r'C:\Users\Developer\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe'
proc=subprocess.Popen([ff,'-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','png','-r','20','-i','-','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p',str(W/'sunny-stroke-review.mp4')],stdin=subprocess.PIPE)
views=[((170,35,93),(0,57,54),170,range(145)),((56,3,84),(15,22,64),40,range(28,111)),((55,115,92),(14,87,55),43,range(28,111))]
for pos,target,scale,frames in views:
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale
 for frame in frames:
  t=meta['times'][frame]
  for part in meta['parts']:
   ob=bpy.data.objects[part['key']+'_'+part['name']];ob.data.vertices.foreach_set('co',data[part['key']][frame].ravel());ob.data.update()
  cue.location=Vector(meta['cue'][frame])
  # Reference ball follows the contact direction solely to inspect follow-through.
  if ball:ball.location.y=110+max(0,t-4.62)*60
  bpy.ops.render.render(write_still=True);proc.stdin.write((W/'motion-frame.png').read_bytes())
proc.stdin.close();rc=proc.wait();assert rc==0
print('Private motion review ready',flush=True)
