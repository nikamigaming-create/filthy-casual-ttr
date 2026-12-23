"""Record actual final-eye frames at wall-clock cadence (Windows, private sim).

Start after `video on`. A sidecar records the source frame and capture age for
every encoded frame, including repeats; it never invents an animation cadence.
No desktop screenshots, input injection, or game assets are used.
"""
import argparse
import json
import mmap
import tempfile
import pathlib
import shutil
import struct
import subprocess
import time
import sys, threading, wave
import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('--pid', type=int, required=True)
parser.add_argument('--out', type=pathlib.Path, required=True)
parser.add_argument('--seconds', type=float, default=30)
parser.add_argument('--audio', action='store_true', help='Record the default WASAPI output loopback with this take.')
parser.add_argument('--lossless', action='store_true', help='Lossless RGB for temporal pixel analysis, not sharing.')
parser.add_argument('--encoder', choices=('libx264', 'h264_nvenc', 'h264_qsv', 'h264_amf'), default='libx264')
parser.add_argument('--fps', type=int, default=30)
parser.add_argument('--max-kbps', type=int, default=0,
                    help='Constrain the libx264 or h264_nvenc VBV for bounded long takes.')
parser.add_argument('--eye', choices=('stereo', 'left', 'right'), default='stereo',
                    help='Keep both eyes for QA or select one complete compositor eye for a showcase.')
parser.add_argument('--stop-file', type=pathlib.Path, help='Finish cleanly and save metadata when this file appears.')
args = parser.parse_args()
if not 0 < args.seconds <= 1200 or not 1 <= args.fps <= 60:
    raise SystemExit('Bounded recording: up to 20 minutes at 1-60 fps')
if args.out.suffix.lower() != '.mp4':
    raise SystemExit('The final-eye recorder requires an MP4 output path')
args.out.parent.mkdir(parents=True, exist_ok=True)
ready_path = args.out.with_suffix('.ready.json')
ready_path.unlink(missing_ok=True)
header = struct.Struct('<8I3Q2I')
source_name = 'private simulator final composited stereo'
transport_version = 2
shared = mmap.mmap(-1, 32*1024*1024,
                   tagname=f'Local\\TTWVR_Seated_FinalEyes_{args.pid}')

def sample():
    for _ in range(15):
        h = header.unpack(shared[:64])
        if h[0] & 1 or h[1] != 0x53435631 or h[6] != args.pid:
            time.sleep(.001)
            continue
        if h[2] != transport_version:
            if struct.unpack('<I', shared[:4])[0] != h[0]:
                continue
            raise RuntimeError('Incompatible compositor. Use the current final-eye runtime.')
        width, height, stride = h[3:6]
        if not (0 < width <= 4096 and 0 < height <= 4096 and stride == width*4
                and header.size + stride*height <= len(shared)):
            if struct.unpack('<I', shared[:4])[0] != h[0]:
                continue
            raise RuntimeError('Invalid final-eye video header')
        pixels = shared[header.size:header.size+stride*height]
        if struct.unpack('<I', shared[:4])[0] == h[0]:
            return h, pixels
    return None

def stopped():
    return args.stop_file is not None and args.stop_file.exists()


def fresh(header):
    return header[10] > 0 and time.perf_counter() - header[9]/header[10] <= 2


deadline = time.perf_counter()+10
first = None
while first is None and not stopped() and time.perf_counter() < deadline:
    frame = sample()
    if frame is not None and fresh(frame[0]):
        first = frame
    else:
        time.sleep(.01)
if first is None:
    raise SystemExit('No live final-eye video transport. Enable video on in the current simulator.')
width, height = first[0][3:5]
eye_offset = 0
output_width = width
if first[0][7] == 1:
    # Film transport: the compositor already sent only the complete right eye.
    if args.eye != 'right':
        raise SystemExit('This transport carries the right eye only')
elif args.eye != 'stereo':
    if width % 2:
        raise SystemExit('Expected equal-width eyes in the stereo transport')
    output_width = width // 2
    eye_offset = output_width if args.eye == 'right' else 0
def selected(pixels):
    # Send only the chosen eye down the pipe. Same pixels, half the traffic.
    if output_width == width:
        return pixels
    rows = np.frombuffer(pixels, np.uint8).reshape(height, width, 4)
    return rows[:, eye_offset:eye_offset+output_width].tobytes()


ffmpeg = shutil.which('ffmpeg')
if not ffmpeg:
    raise SystemExit('ffmpeg required')
if args.lossless:
    encoding = ['-c:v', 'libx264rgb', '-preset', 'veryfast', '-crf', '0', '-pix_fmt', 'bgr24']
elif args.encoder == 'libx264':
    encoding = ['-c:v', args.encoder, '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p']
else:
    encoding = ['-c:v', args.encoder, '-b:v', '3500k', '-maxrate', '5M', '-bufsize', '8M', '-pix_fmt', 'yuv420p']
if args.max_kbps:
    if args.lossless or args.encoder not in ('libx264','h264_nvenc') or not 500<=args.max_kbps<=30000:
        raise ValueError('Use a 500..30000 kbps cap only with libx264 or h264_nvenc')
    if args.encoder=='h264_nvenc':
        encoding=['-c:v',args.encoder,'-preset','p4','-b:v',f'{round(.78*args.max_kbps)}k','-pix_fmt','yuv420p']
    encoding.extend(['-maxrate',f'{args.max_kbps}k','-bufsize',f'{args.max_kbps*2}k'])
records = []
previous = first
audio_stop=threading.Event();audio_thread=None;audio_start=None;audio_error=[]
if args.audio:
    sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'work/audio-capture'))
    import pyaudiowpatch as pa
    audio_api=pa.PyAudio();device=audio_api.get_default_wasapi_loopback()
    audio_rate=int(device['defaultSampleRate']);audio_channels=device['maxInputChannels']
    audio_stream=audio_api.open(format=pa.paInt16,channels=audio_channels,rate=audio_rate,input=True,input_device_index=device['index'],frames_per_buffer=512,start=False)
    audio_path=args.out.with_suffix('.wav')
    def record_audio():
        try:
            with wave.open(str(audio_path),'wb') as w:
                w.setnchannels(audio_channels);w.setsampwidth(2);w.setframerate(audio_rate)
                while not audio_stop.is_set():w.writeframes(audio_stream.read(512,exception_on_overflow=False))
        except Exception as e:audio_error.append(str(e))
    audio_stream.start_stream();audio_start=time.perf_counter()
    audio_thread=threading.Thread(target=record_audio);audio_thread.start()
try:
    with tempfile.TemporaryDirectory(prefix='.final-eye-', dir=args.out.parent) as temp:
        pending = pathlib.Path(temp) / 'take.mp4'
        process = subprocess.Popen([
            ffmpeg, '-hide_banner', '-loglevel', 'warning', '-y', '-f', 'rawvideo',
            '-pixel_format', 'bgra', '-video_size', f'{output_width}x{height}', '-framerate',
            str(args.fps), '-i', 'pipe:0', '-an', *encoding,
            '-movflags', '+faststart', str(pending)
        ], stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        start = time.perf_counter()
        try:
            ready_path.write_text(json.dumps(dict(startQpcSeconds=start,audioStartQpcSeconds=audio_start,pid=args.pid)))
            for index in range(round(args.seconds*args.fps)):
                if stopped():
                    break
                wait = start+index/args.fps-time.perf_counter()
                if wait > 0:
                    time.sleep(wait)
                # A nominal sample can fall just before the next publication.
                # Borrow at most 1/3 frame from this interval, never move the
                # next deadline and never synthesize or interpolate a view.
                if index:
                    limit=start+(index+1/3)/args.fps
                    while time.perf_counter()<limit:
                        incoming=header.unpack(shared[:64])
                        if incoming[8]!=previous[0][8]:break
                        time.sleep(.0006)
                current = sample()
                h, pixels = current if current is not None else previous
                if not fresh(h):
                    raise RuntimeError('Final-eye compositor stopped sending frames')
                if h[3:5] != (width, height):
                    raise RuntimeError('Final-eye frame dimensions changed during the take')
                process.stdin.write(selected(pixels))
                records.append(dict(frame=index, wallSeconds=time.perf_counter()-start,
                                    sourceFrame=h[8], sourceQpc=h[9], qpcFrequency=h[10],
                                    layers=h[11], projectionViews=h[12],
                                    repeated=index > 0 and h[8] == previous[0][8],
                                    readRetryExhausted=current is None))
                previous = (h, pixels)
        finally:
            try:
                process.stdin.close()
            finally:
                try:
                    code = process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                    raise
        if code or not records:
            raise SystemExit(code or 'No final-eye frames were recorded')
        pending.replace(args.out)
finally:
    if audio_thread:
        audio_stop.set();audio_thread.join(timeout=5);audio_stream.stop_stream();audio_stream.close();audio_api.terminate()
    shared.close()

meta = dict(pid=args.pid, source=source_name, transportVersion=transport_version, eye=args.eye,
            audio=args.audio,lossless=args.lossless,audioStartOffsetSeconds=(audio_start-start if audio_start else None),
            audioErrors=audio_error, width=output_width, height=height, fps=args.fps,
            encodedFrames=len(records), wallSeconds=time.perf_counter()-start,
            repeatedFrames=sum(r['repeated'] for r in records), ffmpegExit=code, frames=records)
args.out.with_suffix('.json').write_text(json.dumps(meta, indent=2))
print(json.dumps({k:v for k,v in meta.items() if k != 'frames'}))
