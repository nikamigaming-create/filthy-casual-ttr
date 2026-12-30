# Pool match recording

Start Fallout VR with the current project OpenXR simulator and enable its final-eye feed with the simulator command **video on**. Before accepting a pool match, run **Record Pool Matches.cmd** from the mod folder. When the match ends, the recorder saves up to 45 seconds of highlights in **Videos\Filthy Casuals**. Python 3 and FFmpeg on PATH are required. Press Ctrl+C to disarm. This recorder requires the final-eye feed, which the standard Virtual Desktop runtime does not provide.

The highlight editor uses match events to favor pockets, shots and the final result. It records the completed right-eye compositor image locally, with no audio or uploads.

Options, passed after the command name:

- `--mode full`: keep the full take.
- `--only-completed`: skip matches you leave early.
- `--output "D:\Pool Clips"`: change the save folder.
- `--highlight-seconds 60`, `--max-minutes 15`, `--fps 30`: set the limits.
- `--encoder h264_nvenc`: try NVIDIA hardware encoding. Use `h264_qsv` for Intel or `h264_amf` for AMD if available. The default is software encoding.

Pool match recordings use the same compositor feed as showcase takes. The player head is restored only for a supported external camera far enough from the player's face. Set `ThirdPersonHead=0` under `[Recording]` in SeatedControls.ini to turn that off. First-person VR still hides the player face.
