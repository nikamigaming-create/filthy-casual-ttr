"""Opt-in local match recorder. Uses the shared final-eye compositor recorder."""
import argparse
import ctypes
from ctypes import wintypes
import json
import mmap
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from eyebot_clip_library import ClipLibrary

MAGIC = 0x46435052
STATE = struct.Struct("<10Iq")
NAME = r"Local\FC_Pool_Recorder_"


def read(mapping, pid):
    first = STATE.unpack(mapping[:STATE.size])
    if first[0] & 1 or first[1:3] != (MAGIC, pid):
        return None
    if first[0] != struct.unpack("<I", mapping[:4])[0]:
        return None
    return first[3:-1]


def highlights(events, duration, limit):
    """Join shots/turns/pockets, include the finish and cap the reel."""
    ranked = []
    for at, event in events:
        if event == "start":
            ranked.append((1, max(0., at), min(duration, at+2.)))
        else:
            priority = {"finish": 5, "pocket": 4, "shot": 3, "turn": 2}[event]
            ranked.append((priority, max(0., at-2.4), min(duration, at+3.4)))
    selected = []
    for _, a, b in sorted(ranked, key=lambda x: (-x[0], x[1])):
        if b-a < .3:
            continue
        merged = []
        for c, d in sorted(selected+[(a, b)]):
            if merged and merged[-1][1]+.15 >= c:
                merged[-1] = (merged[-1][0], max(merged[-1][1],d))
            else:
                merged.append((c,d))
        if sum(d-c for c,d in merged) <= limit:
            selected = merged
    return selected


def capture(pid, path, fps, minutes, encoder, stop_file):
    recorder = Path(__file__).with_name("record-eyes.py")
    if not recorder.is_file():
        recorder = Path(__file__).resolve().parents[1]/"tests"/"record-eyes.py"
    for old in (path, path.with_suffix('.json'), stop_file):
        old.unlink(missing_ok=True)
    return subprocess.Popen([sys.executable, str(recorder), "--pid", str(pid), "--out", str(path),
        "--seconds", str(minutes*60), "--fps", str(fps), "--eye", "right",
        "--encoder", encoder, "--stop-file", str(stop_file)])


def stop(proc, stop_file):
    if proc.poll() is None:
        stop_file.touch()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=5)
            return 1
    return proc.returncode

def save(ffmpeg, raw, out, events, duration, selection, limit):
    if not raw.exists() or raw.stat().st_size < 4096:
        raise RuntimeError("No final-eye video frames were captured.")
    # Refuse blank final-eye output.
    result = subprocess.run([ffmpeg,"-hide_banner","-nostats","-ss",str(max(0.,duration/2-1)),
        "-t","2","-i",str(raw),"-vf","blackdetect=d=1:pic_th=0.96","-an","-f","null","NUL"],
        check=True,capture_output=True,text=True)
    if "black_start:" in result.stderr:
        raise RuntimeError("The final-eye recording is blank; no clip was kept.")
    if selection=="full":
        subprocess.run([ffmpeg,"-v","error","-i",str(raw),"-c","copy","-movflags","+faststart",str(out)],check=True)
        return
    segments=highlights(events,duration,limit)
    if not segments:
        return
    chain=";".join(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{i}]"
                   for i,(a,b) in enumerate(segments))
    chain+=";"+"".join(f"[v{i}]" for i in range(len(segments)))+f"concat=n={len(segments)}:v=1:a=0[v]"
    subprocess.run([ffmpeg,"-v","error","-i",str(raw),"-filter_complex",chain,
        "-map","[v]","-c:v","libx264","-preset","veryfast","-crf","20","-movflags","+faststart",str(out)],check=True)


def find_pid():
    text = subprocess.check_output(["tasklist","/FI","IMAGENAME eq FalloutNV.exe","/FO","CSV","/NH"],text=True)
    matches=re.findall(r'^"FalloutNV\.exe","(\d+)"',text,re.MULTILINE|re.IGNORECASE)
    if len(matches)!=1:
        raise SystemExit("Launch exactly one Fallout: New Vegas VR session, then run this recorder.")
    return int(matches[0])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["full","highlights"],default="highlights")
    ap.add_argument("--output",type=Path,default=Path.home()/"Videos"/"Filthy Casuals")
    ap.add_argument("--max-minutes",type=int,choices=range(1,21),default=10,metavar="1-20")
    ap.add_argument("--highlight-seconds",type=int,choices=range(10,181),default=45,metavar="10-180")
    ap.add_argument("--fps",type=int,choices=[24,30,60],default=30)
    ap.add_argument("--encoder",choices=["libx264","h264_nvenc","h264_qsv","h264_amf"],default="libx264")
    ap.add_argument("--only-completed",action="store_true",help="Skip matches you leave before the result")
    ap.add_argument("--events-only",action="store_true",help="Test match detection; do not record any video")
    ap.add_argument("--pid",type=int)
    ap.add_argument("--review",action="store_true",help="Put new clips in the Eyebot review inbox")
    action=ap.add_mutually_exclusive_group()
    action.add_argument("--list-clips",action="store_true")
    action.add_argument("--keep-clip",metavar="CLIP_ID")
    action.add_argument("--discard-clip",metavar="CLIP_ID")
    action.add_argument("--preview-frame",metavar="CLIP_ID")
    ap.add_argument("--at",type=float,default=0,help="Time of the CRT preview frame in seconds")
    args=ap.parse_args()
    library=ClipLibrary(args.output)
    if args.list_clips:
        print(json.dumps(library.list(),indent=2))
        return
    if args.keep_clip:
        library.keep(args.keep_clip)
        return
    if args.discard_clip:
        library.delete(args.discard_clip)
        return
    ffmpeg=shutil.which("ffmpeg")
    if args.preview_frame:
        if not ffmpeg:
            raise SystemExit("FFmpeg is required for the CRT preview.")
        import sys
        sys.stdout.buffer.write(library.preview(args.preview_frame,ffmpeg,args.at))
        return
    if not ffmpeg and not args.events_only:
        raise SystemExit("Install FFmpeg and put it on PATH, or use --events-only.")
    pid=args.pid or find_pid()
    args.output.mkdir(parents=True,exist_ok=True)
    kernel=ctypes.windll.kernel32
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=kernel.OpenProcess(0x100000,False,pid)
    if not handle:
        raise SystemExit("Cannot watch the game process.")
    proc=None
    try:
        with mmap.mmap(-1,4096,tagname=NAME+str(pid)) as mapping, tempfile.TemporaryDirectory(prefix=".pool-record-",dir=args.output) as temp:
            raw=Path(temp)/"match.mp4"
            stop_file=Path(temp)/"stop"
            previous=None
            start=0.
            events=[]
            print("Pool recording armed. Start a match. Ctrl+C disarms it.",flush=True)
            def finish(complete):
                nonlocal proc
                elapsed=min(args.max_minutes*60,time.perf_counter()-start)
                if proc:
                    valid=stop(proc,stop_file)==0
                    proc=None
                else:
                    valid=args.events_only
                if not valid or (args.only_completed and not complete):
                    return
                stem="Pool-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                if not args.events_only:
                    try:
                        out=args.output/(stem+".mp4")
                        save(ffmpeg,raw,out,events,elapsed,args.mode,args.highlight_seconds)
                        if not out.exists():
                            return
                    except (RuntimeError,subprocess.CalledProcessError) as exc:
                        print(str(exc),flush=True)
                        out.unlink(missing_ok=True)
                        return
                metadata={"complete":complete,"seconds":elapsed,"events":events}
                if args.events_only:
                    (args.output/(stem+".json")).write_text(json.dumps(metadata,indent=2))
                else:
                    library.publish(stem,metadata,kept=not args.review)
                print("Saved "+stem,flush=True)
            while kernel.WaitForSingleObject(handle,0)==258:
                state=read(mapping,pid)
                if state and state!=previous:
                    match,mode,status,shots,turn,pockets,winner=state
                    if status==1 and (not previous or match!=previous[0]):
                        if start:
                            finish(False)
                        events=[(0.,"start")]
                        start=time.perf_counter()
                        if not args.events_only:
                            proc=capture(pid,raw,args.fps,args.max_minutes,args.encoder,stop_file)
                        print(f"Pool match {match} (mode {mode}) started.",flush=True)
                    if start and previous and match==previous[0]:
                        at=time.perf_counter()-start
                        for changed,name in [(shots>previous[3],"shot"),(turn!=previous[4],"turn"),(pockets>previous[5],"pocket")]:
                            if changed:
                                events.append((at,name))
                        if status!=1:
                            if status==3:
                                events.append((at,"finish"))
                            finish(status==3)
                            start=0.
                    previous=state
                time.sleep(.05)
            if start:
                finish(False)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            if proc:
                stop(proc,stop_file)
        finally:
            kernel.CloseHandle(handle)


if __name__=="__main__":
    main()
