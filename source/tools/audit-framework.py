"""List first-party C++ sources and their statically visible integration boundaries."""
from pathlib import Path
import csv
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOMAINS = ("", "vehicle-vr", "eyebot", "pool-vr", "settlement-vr", "enclave-vr",
           "local-runtime", "support", "xrsim")
TARGETS = {
    "core": ["plugin.cpp"], "input": ["input_layer.cpp"],
    "devices": ["eyebot/plugin.cpp"],
    "vehicles": ["vehicle-vr/plugin.cpp", "vehicle-vr/input_layer.cpp"],
    "pool": ["pool-vr/plugin.cpp", "pool-vr/input_layer.cpp"],
    "settlements": ["settlement-vr/plugin.cpp"], "troops": ["enclave-vr/plugin.cpp"],
    "physical workshop": ["workshop-plugin.cpp"], "support": ["support/support.cpp"],
    "local Link helper": ["local-runtime/LocalMetaLink.cpp"],
    "simulator": sorted(str(p.relative_to(ROOT)) for p in (ROOT / "xrsim").glob("*.cpp")),
}
SIGNALS = {
    "script": r"\b(?:expression|compile|CompileScript|DispatchEvent|GetFormFromMod)\b",
    "menu": r"\b(?:InjectUIXML|SetUIFloat|GetUIFloat|SetUIString|SetOnMenuClickEventHandler)\b",
    "XR": r"\b(?:Xr[A-Z]\w+|xr[A-Z]\w+)\b",
    "graphics": r"\b(?:IDirect3D\w*|D3D\w+|ID3D\w+)\b",
    "private layout": r"\bscene::field\s*<|\+\s*0x[\dA-Fa-f]{4,}|reinterpret_cast<[^;\n]+>\(0x[\dA-Fa-f]{5,}",
    "interception": r"\b(?:VirtualProtect|FlushInstructionCache|WriteProcessMemory|DetourAttach)\s*\(",
}

def main():
    sources = {}
    for domain in DOMAINS:
        for p in (ROOT / domain).iterdir():
            if p.is_file() and p.suffix in {".hpp", ".cpp", ".h", ".c"}:
                sources[p] = p.read_text(encoding="utf-8-sig", errors="replace")
    owners = {p: [] for p in sources}
    for target, roots in TARGETS.items():
        seen = set()
        pending = [ROOT / name for name in roots]
        while pending:
            path = pending.pop()
            if path in seen or path not in sources:
                continue
            seen.add(path)
            owners[path].append(target)
            for name in re.findall(r'^\s*#\s*include\s*"([^"]+)"', sources[path], re.M):
                pending.append((path.parent / name).resolve())
    rows = csv.writer(sys.stdout, lineterminator="\n")
    rows.writerow(("file", "including targets", "direct source signals"))
    for p in sorted(sources):
        hits = [name for name, pattern in SIGNALS.items() if re.search(pattern, sources[p])]
        rows.writerow((p.relative_to(ROOT).as_posix(), " | ".join(owners[p]), " | ".join(hits)))

if __name__ == "__main__":
    main()
