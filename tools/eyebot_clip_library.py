"""Local clip library for the Eyebot, used by the optional pool recorder.

The recorder publishes only complete MP4s. A separate in-game client can ask
for the list and choose Keep or Delete by ID; it never submits a file path.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess

CLIP = re.compile(r"Pool-\d{8}-\d{6}-\d{6}\Z")


class ClipLibrary:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _paths(self, clip_id):
        if not CLIP.fullmatch(clip_id):
            raise ValueError("Unknown clip ID")
        return self.root/(clip_id+".mp4"), self.root/(clip_id+".json")

    def _write(self, target, record):
        temp = target.with_suffix(".json.new")
        temp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        temp.replace(target)

    def publish(self, clip_id, metadata, kept=False):
        video, details = self._paths(clip_id)
        if not video.is_file() or video.stat().st_size < 4096:
            raise ValueError("Clip is missing or incomplete")
        record = {**metadata, "clipId":clip_id,"state":"kept" if kept else "inbox",
                  "recordedUtc":datetime.now(timezone.utc).isoformat()}
        self._write(details, record)

    def list(self):
        items = []
        for path in self.root.glob("Pool-*.json"):
            try:
                video, details = self._paths(path.stem)
                if video.is_symlink() or details.is_symlink() or not video.is_file():
                    continue
                record=json.loads(details.read_text(encoding="utf-8"))
                if record.get("clipId")==path.stem:
                    items.append(record)
            except (ValueError, OSError, AttributeError):
                continue
        return sorted(items,key=lambda item:item["clipId"],reverse=True)

    def preview(self, clip_id, ffmpeg, seconds=0):
        video, _=self._paths(clip_id)
        if not any(item["clipId"]==clip_id for item in self.list()):
            raise ValueError("Clip is not available")
        at=float(seconds)
        if not 0<=at<=1800:
            raise ValueError("Preview time outside the clip")
        # Tint only the decoded preview; never write to the source MP4.
        return subprocess.check_output([ffmpeg,"-v","error","-ss",str(at),"-i",str(video),
            "-frames:v","1","-vf",
            "scale=w=320:h=240:force_original_aspect_ratio=decrease,format=rgb24,"
            "colorchannelmixer=rr=.06:rg=.20:rb=.02:gr=.22:gg=.70:gb=.08:br=.08:bg=.27:bb=.03",
            "-f","image2pipe","-vcodec","png","pipe:1"])

    def keep(self, clip_id):
        video, details = self._paths(clip_id)
        if video.is_symlink() or details.is_symlink() or not video.is_file():
            raise ValueError("Clip is not available")
        record=json.loads(details.read_text(encoding="utf-8"))
        if record.get("clipId") != clip_id:
            raise ValueError("Clip was not made by this recorder")
        record["state"]="kept"
        self._write(details,record)

    def delete(self,clip_id):
        # Recheck provenance immediately before moving to the private trash.
        video, details = self._paths(clip_id)
        if video.is_symlink() or details.is_symlink() or not video.is_file():
            raise ValueError("Clip is not available")
        record=json.loads(details.read_text(encoding="utf-8"))
        if record.get("clipId")!=clip_id:
            raise ValueError("Clip was not made by this recorder")
        trash=self.root/".eyebot-trash"
        trash.mkdir(exist_ok=True)
        if trash.is_symlink() or trash.resolve().parent!=self.root.resolve():
            raise ValueError("Invalid clip trash folder")
        if (trash/video.name).exists() or (trash/details.name).exists():
            raise ValueError("A discarded copy already exists")
        video.rename(trash/video.name)
        try:
            details.rename(trash/details.name)
        except OSError:
            (trash/video.name).rename(video)
            raise
