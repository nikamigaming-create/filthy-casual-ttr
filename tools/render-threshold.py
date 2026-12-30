"""Make a bounded background render. The private game assets are temporary."""
from pathlib import Path
import tempfile,subprocess as sp,sys,zipfile
root=Path(__file__).resolve().parents[1]
out=root/'outputs'
credit='--credit' in sys.argv
ranger='--ranger' in sys.argv or credit
proof='--proof' in sys.argv
with tempfile.TemporaryDirectory(dir=root/'work',prefix='threshold-') as wd:
    d=Path(wd)
    import threshold_rig
    threshold_rig.prepare(d,ranger)
    if ranger:
        import ranger_props
        ranger_props.prepare(d)
    with zipfile.ZipFile(out/'Filthy-Casuals-TTR-1.2-Gameplay-QA.zip') as z:
        for i in range(3):
            (d/f'page{i}.dds').write_bytes(z.read(f'ControlsBook/textures/FilthyCasual/Book/page-{i:02}.dds'))
    ff=['ffmpeg','-v','error','-y']
    sp.run(ff+['-ss','1.2','-i',str(out/'FC-Book-Live.mp4'),'-frames:v','1',str(d/'arrival.png')],check=True)
    cmd=['D:/SteamLibrary/steamapps/common/Blender/blender.exe','-b','--factory-startup','-t','4','--python-exit-code','1','-P',str(root/'tools/threshold.py'),'--',wd]
    if ranger:cmd+=['--ranger']
    if credit:cmd+=['--credit']
    if proof:cmd+=['--proof']
    with (d/'blender.log').open('wb') as log:
        code=sp.call(cmd,stdout=log,stderr=sp.STDOUT)
    print((d/'blender.log').read_text(errors='replace')[-540:])
    if code:raise RuntimeError('Blender failed')
    if proof:
        import cv2,numpy as np
        thumbs=[cv2.resize(cv2.imread(str(f)),(400,225)) for f in sorted(d.glob('*.jpg'))]
        cv2.imwrite(str(root/'work/threshold-check.jpg'),np.vstack([np.hstack(thumbs[j:j+3]) for j in (0,3,6)]))
    else:
        assert len(list(d.glob('*.jpg')))==(108 if credit else 192 if ranger else 336)
        sp.run(ff+['-framerate','24','-i',str(d/'%04d.jpg'),'-c:v','h264_nvenc','-cq','15','-b:v','0','-pix_fmt','yuv420p',str(d/'threshold.mp4')],check=True)
        (d/'threshold.mp4').replace(out/('FC-Summon.mp4' if credit else 'FC-Ranger-Stage.mp4' if ranger else 'FC-Threshold.mp4'))
