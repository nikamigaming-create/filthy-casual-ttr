"""Continuous pair of composited eyes for a real private scratch and replacement.

Use after installer_take's stereo source check and compare_eye_frames. No setup
teleport, crossfade, cadence change, motion interpolation or half-eye crops.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from compare_eye_frames import report
from qa_key_clips import verify_stream
from qa_terminal_report import HOST, OUT, RAW, read, sha, need, check_record


def validate(take, probe, frames, start):
    session = take["session"]
    capture = take["capture"]
    count, fps = probe["frames"], probe["fps"]
    need(all(session[k] == v for k, v in HOST.items()) and
         check_record(take) and take["sameSession"] and capture["eye"] == "stereo" and
         take["case"] == "tour" and take["args"][0] == "scratch" and
         capture["transportVersion"] == 2 and not take["gaps"] and
         count == len(frames) == take["stereoPairs"] == take["frameCount"] and
         probe["pose"]["exact"] == count and not probe["pose"]["past"] and
         not probe["pose"]["missesDuring"] and probe["optics"]["uncovered"] == [0, 0],
         "Need an accepted complete stereo scratch with both eyes covered")
    need(0 <= start < count and count / fps < 125 and
         all(not r["repeated"] and not r["readRetryExhausted"] and
             (i == 0 or r["sourceFrame"] > frames[i - 1]["sourceFrame"])
             for i, r in enumerate(frames) if i >= start), "Stale or repeated frame in excerpt")

    def single(label):
        row, = (r for r in take["events"] if r["label"] == label)
        return row

    aim, stroke, placed, end = map(single, ("scratch aim", "scratch stroke", "white placed", "scratch exit"))
    need(aim["t"] < stroke["t"] < placed["t"] < end["t"] < count / fps and
         start / fps + 3 <= stroke["t"] and
         aim["generation"] == stroke["generation"] == placed["generation"] and
         stroke["contacts"] == stroke["shots"] == placed["shots"] == 1 and
         stroke["inhand"] and not placed["placed"] and
         placed["before"] == stroke["white"] and placed["after"] == aim["before"] and
         end["hp"] == aim["hp"] and end["cues"] == aim["cues"] and not end["active"],
         "Unexpected scratch, reset, cue count or player health")
    return [dict(r, atSeconds=round(r["t"] - start / fps, 3)) for r in (stroke, placed, end)]


def verified_excerpt(archive):
    """Verify the packaged video and source comparison after retiring the raw take."""
    path = OUT / "Scratch-stereo.json"
    if not path.is_file():
        return
    need(path.resolve() == path, "Linked stereo receipt")
    row = read(path)
    if row["archive"] != archive:
        return
    need(row["file"] == "Scratch-stereo.mp4" and
         re.fullmatch(r"Frame-checks/[a-z0-9-]{1,50}\.json", row["comparison"]),
         "Unexpected excerpt reference")
    movie, study = OUT / row["file"], OUT / row["comparison"]
    need(all(p.resolve() == p and p.is_file() for p in (movie, study)) and
         sha(movie) == row["sha256"] and sha(study) == row["comparisonSha"], "Recheck the clip")
    probe = read(study)["probe"]
    need(probe["host"] == row["host"] == HOST["hostSha"] and probe["archive"] == archive and
         probe["sha256"] == row["source"] and probe["check"] == row["check"] and
         probe["xrRuntime"] == row["runtime"] and probe["accepted"] and
         probe["optics"]["uncovered"] == [0, 0] and probe["pose"]["exact"] == probe["frames"] and
         probe["fps"] == row["fps"] and 0 <= row["start"] < probe["frames"] and
         probe["frames"] - row["start"] == row["frames"] and row["repeats"] == 0,
         "Source comparison changed")
    events = row["events"]
    need([r["label"] for r in events] == ["scratch stroke", "white placed", "scratch exit"] and
         all(0 <= r["atSeconds"] < row["frames"] / row["fps"] and
             r["atSeconds"] == round(r["t"] - row["start"] / row["fps"], 3) for r in events),
         "Events outside the recording")
    verify_stream(movie, row["fps"], row["frames"], "stereo")
    return row


def publish(label, start):
    need(re.fullmatch("[a-z0-9-]{1,50}", label) and RAW.resolve() == RAW and OUT.resolve() == OUT,
         "Use a local recording label")
    source = RAW / (label + ".mp4")
    target = OUT / "Scratch-stereo.mp4"
    receipt = target.with_suffix(".json")
    evidence = OUT / "Frame-checks" / (label + ".json")
    need(all(p.resolve() == p for p in (source, target, receipt, evidence)), "Unexpected path")
    probe = json.loads(json.dumps(report(source)))
    need(read(evidence)["probe"] == probe, "Different source comparison")
    take = read(source.with_suffix(".check.json"))
    frames = read(source.with_suffix(".json"))["frames"]
    events = validate(take, probe, frames, start)
    count = len(frames) - start
    with TemporaryDirectory(dir=RAW) as folder:
        clip = Path(folder) / target.name
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "2",
                        "-i", str(source), "-map", "0:v:0", "-an", "-map_metadata", "-1",
                        "-vf", f"trim=start_frame={start},setpts=PTS-STARTPTS",
                        "-c:v", "libx264", "-preset", "veryfast", "-threads", "3",
                        "-crf", "16", "-maxrate", "9M", "-bufsize", "16M",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(clip)], check=True)
        verify_stream(clip, probe["fps"], count, "stereo")
        detail = dict(file=target.name, sha256=sha(clip), source=probe["sha256"], check=probe["check"],
                      task="Simulator stereo, scratch and ball in hand", shot=take["session"]["shotConfig"],
                      host=probe["host"], archive=probe["archive"], runtime=probe["xrRuntime"],
                      roadTest=take["session"].get("roadMaterial", {}).get("test"),
                      comparison=evidence.relative_to(OUT).as_posix(), comparisonSha=sha(evidence),
                      frames=count, fps=probe["fps"], start=start, repeats=0, events=events)
        staged = clip.with_suffix(".json")
        staged.write_text(json.dumps(detail, indent=2) + "\n", encoding="utf-8")
        clip.replace(target)
        staged.replace(receipt)
    print(target.name, count, "frames", detail["sha256"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("label")
    cli.add_argument("--start", type=int, required=True)
    args = cli.parse_args()
    publish(args.label, args.start)
