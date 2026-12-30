"""One bounded private portrait trial. The private launcher supplies every game resource."""
import base64
import hashlib
from pathlib import Path
import sys
import time

import cv2
import numpy as np
import flat_desktop
import card_fixture
import wire
from boxes import press
from room import do, quiet

EXTRA_MODS = ("JohnnyGuitar Settings", "JohnnyGuitar NVSE")
PLUGINS = []
MOD = Path(__file__).resolve().parents[2] / "build/license-photo/mod"
MENU = "RaceSexMenu/NOGLOW_BRANCH/RSM_Background"
DRAFT = 'player.AuxVarGetFlt "*FCLPhotoState"'


def require(value, name):
    if not value:
        raise RuntimeError(name)


def prepare(root):
    flat_desktop.guard()
    require(root.name.startswith("private-wire-") and root == root.resolve() and wire.WIRE == root / "wire",
            "Not the disposable launcher's new private game")
    require((MOD / "NVSE/Plugins/FCLicensePhoto.dll").is_file(), "Build FCLicensePhoto first")
    sys.path.insert(0, str(Path(sys.argv[0]).resolve().parents[1] / "map-world"))
    import license_card
    stock = root / "paper"
    stock.mkdir()
    license_card.make_art(stock)
    hall = Path(sys.argv[sys.argv.index("--hall") + 1]).resolve()
    card_fixture.overlay(stock, hall, license_card)
    for name in ("license.dds", "license_photo.dds"):
        require((stock / "textures/FCVault" / name).is_file(), "Use the current UI artwork builder")
    return {"OpenNV": stock, "HallResources": hall, "Photo": MOD}


def request(command, expected, timeout=6):
    require(do(f'player.AuxVarSetFlt "*FCLPhoto" {command}') == "1", "Command rejected")
    until = time.monotonic() + timeout
    state = "?"
    while time.monotonic() < until:
        if wire.script('player.AuxVarGetFlt "*FCLPhoto"', 3) == "0":
            state = wire.script(DRAFT, 3)
            if state == str(expected):
                return
            if state.startswith("-"):
                break
        time.sleep(.12)
    raise RuntimeError(f"Photo command {command} returned state {state}, expected {expected}")


def stored():
    n = int(wire.script('player.AuxVarSize "_FCLPhotoData"', 3))
    require(0 < n <= 48, "Missing or oversized co-save record")
    code = "".join(wire.script(f'player.AuxVarGetStr "_FCLPhotoData" {i}', 3) for i in range(n))
    require(code.startswith("J1:"), "Unknown co-save format")
    raw = base64.b64decode(code[3:], validate=True)
    pixels = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    require(pixels is not None and pixels.shape == (160, 128, 3), "Wrong stored photo dimensions")
    print("photo", n, "parts", len(code), "characters", flush=True)
    return hashlib.sha256(raw).digest(), pixels


def change_appearance():
    before = wire.script("player.GetIsSex Female", 3)
    require(before in ("0", "1"), "Cannot identify initial appearance")
    want = "Female" if before == "0" else "Male"
    # The list is shared with the race/hair pages. Its indices vary with the active plugins.
    for index in [68, 69, *range(67, 39, -1), *range(70, 120), *range(40)]:
        item = f"{MENU}/RSM_list_item:{index}"
        if wire.script(f'GetUIString "{item}/string"', 3) != want:
            continue
        require(do(f'ClickMenuButton "{item}" 1') == "1", "Cannot change appearance")
        time.sleep(.9)
        require(wire.script("player.GetIsSex Female", 3) == str(1 - int(before)), "Appearance did not change")
        print("changed the actor in a second appearance menu", flush=True)
        return
    raise RuntimeError("No native appearance row")


def native_menu(arm=True, swap=False):
    if arm:
        require(do('player.AuxVarSetFlt "*FCLPhoto" 1') == "1", "Cannot arm photo")
    require(do("ShowRaceMenu") == "1" and wire.wait("race_menu", "1", 10), "Appearance did not open")
    time.sleep(2)
    if arm:
        require(wire.script(DRAFT, 4) == "1", "No native draft in RaceSexMenu")
        if not swap:
            x, y = (int(float(wire.script("GetCursorPos " + axis, 3))) for axis in "XY")
            require((x, y) == (640, 360), f"Expected centered game cursor, got ({x}, {y})")
            visible = 0
            for trial in range(3):
                if trial:
                    time.sleep(.12)
                frame = sample(wire.WIRE.parent)
                visible = max(visible, int((frame[y:y+24, x:x+19] > 125).sum()))
                if visible > 20:
                    break
            print("restored game cursor bright pixels", visible, flush=True)
            require(visible > 20, "The on-screen game cursor should still be visible")
    if swap:
        change_appearance()
    for _ in range(4):
        require(do(f'ClickMenuButton "{MENU}/RSM_next_button" 1') == "1", "Next page")
        time.sleep(.9)
    require(wire.wait("message", "1", 6) and press("Yes") is True, "Confirm appearance")
    require(wire.wait("race_menu", "0", 10), "Appearance did not close")
    time.sleep(1)


def sample(root):
    """Only return aggregate template agreement. Retire the frame before analysing it."""
    flat_desktop.guard()
    path = root / "portrait.bmp"
    require(root.name.startswith("private-wire-") and path.resolve().parent == root and not path.exists(),
            "Unexpected frame path")
    try:
        require(wire.order("picture", str(path), 8) == "taken", "Cannot sample private game")
        frame = cv2.imread(str(path))
    finally:
        path.unlink(missing_ok=True)
    require(frame is not None, "Unreadable private frame")
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def locate(gray, expected):
    photo = cv2.cvtColor(expected, cv2.COLOR_BGR2GRAY)
    scores = []
    # Scale both sides of the search to avoid a full-resolution scan per candidate.
    gray = cv2.resize(gray, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    for w in range(32, min(200, gray.shape[1] // 2), 2):
        tile = cv2.resize(photo, (w, round(w * 1.25)), interpolation=cv2.INTER_AREA)
        result = cv2.matchTemplate(gray, tile, cv2.TM_CCOEFF_NORMED)
        _, score, _, point = cv2.minMaxLoc(result)
        scores.append((float(score), w * 2, point))
    return max(scores)


def compare(root, expected):
    frame = sample(root)
    score, width, _ = locate(frame[:, :frame.shape[1] // 3], expected)
    print("menu image agreement", round(score, 3), "width", width, flush=True)
    require(score > .75, "Signed photo missing from visible card")


def inspect_ink(frame, width, point):
    """Measure the independently inked fields relative to the located face on a head-on test card."""
    scale = width / 400
    left = 2 * point[0] - scale * 52
    top = 2 * point[1] - scale * 327
    # Keep the original footer, photo and card borders out of the measurements.
    fields = [(525, 301, 330, 48), (370, 889, 480, 31)]
    fields += [(x - 38, 759, 76, 50) for x in (556, 704, 847, 991, 1134, 1277, 1422)]
    ink = []
    for x, y, w, h in fields:
        x0, x1 = round(left + scale * x), round(left + scale * (x + w))
        y0, y1 = round(top + scale * y), round(top + scale * (y + h))
        if x0 < 0 or x1 > frame.shape[1] or y0 < 0 or y1 > frame.shape[0]:
            return False
        low, high = np.percentile(frame[y0:y1, x0:x1], [6, 82])
        ink.append(round((high - low) / max(1, high), 2))
    print("name, issue and seven score contrasts", *ink, flush=True)
    return min(ink) > .18


def verify_world(root, expected):
    for angle, height in ((-90, 106), (90, 106), (-90, 96), (90, 96)):
        require(card_fixture.position(angle, height) == "1", "Cannot turn card")
        time.sleep(1)
        frame = sample(root)
        score, width, point = locate(frame, expected)
        print("world image agreement", round(score, 3), "width", width, "angle", angle, "z", height, flush=True)
        if score > .68 and inspect_ink(frame, width, point):
            return
    raise RuntimeError("No visible signed face on either side of the diagnostic card")


def show(root, menu, command, pixels=None):
    if menu == "MessageMenu":
        require(do('MessageBoxEx "License photo test|Return"') == "1" and wire.wait("message", "1", 6),
                "Private card dialog failed")
    require(wire.script(f'InjectUIXML "{menu}" "menus\\prefabs\\FCVault\\license.xml"', 4) == "1", "Insert card")
    time.sleep(.5)
    request(command, command)
    require(do(f'SetUIFloat "{menu}/FCVaultLicense/Portrait/alpha" 255') == "1", "Reveal photo")
    time.sleep(.5)
    if pixels is not None:
        compare(root, pixels)
    if menu == "MessageMenu":
        require(press("Return") is True, "Close card")
    else:
        require(do(f'UnloadUIComponent "{menu}/FCVaultLicense"') == "1", "Unload card")
    time.sleep(.5)


def save(profile, name):
    path = profile / "saves" / (name + ".fos")
    require(not path.exists(), "Refusing to replace a save")
    wire.order("console", "save " + name, 8)
    time.sleep(4)
    require(path.is_file(), "No disposable save")


def load(name):
    wire.order("console", "load " + name, 10)
    time.sleep(7)
    require(wire.alive() and wire.wait("any_menu", "0", 10), "Private reload did not finish")


def run(profile):
    flat_desktop.guard()
    root = wire.WIRE.parent
    require(root.name.startswith("private-wire-") and profile == root / "organizer/profiles/new-vegas",
            "Unexpected profile")
    log = root / "game/FCLicensePhoto.log"
    try:
        require(wire.wait("main_menu", "1", 65), "No main menu")
        time.sleep(4)
        wire.order("console", "coc FCStop", 8)
        require(wire.wait("cell", "000D00 kind 57", 20), "No stop")
        time.sleep(6)
        quiet()
        save(profile, "PhotoEmpty")
        native_menu()
        pending = []
        try:
            show(root, "MessageMenu", 5)
        except RuntimeError as error:
            pending.append(str(error))
            print("preview failed", error, flush=True)
            require(press("Return") is True, "Close diagnostic preview")
            time.sleep(.5)
        request(2, 2)
        signed, pixels = stored()
        # In the 1280 x 720 baseline, the unmodified cursor occupied 16 pixels
        # in this small region to the right of the test actor's face.
        spot = pixels[96:111, 96:110]
        bright = int(((spot[:, :, 2] > 145) & (spot[:, :, 1] > 85)).sum())
        print("signed cursor-region bright pixels", bright, flush=True)
        require(bright < 5, "The game cursor remains on the signed photo")
        detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        gray = cv2.equalizeHist(cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY))
        faces = detector.detectMultiScale(gray, 1.05, 3, minSize=(45, 45))
        print("stored face detections", len(faces), flush=True)
        require(len(faces) > 0, "Expected the player's face in the portrait")
        try:
            show(root, "HUDMainMenu", 3, pixels)
        except RuntimeError as error:
            pending.append(str(error))
            print("HUD failed", error, flush=True)
            require(do('UnloadUIComponent "HUDMainMenu/FCVaultLicense"') == "1", "Close diagnostic HUD")
            time.sleep(.5)
        card_fixture.issue()
        try:
            card_fixture.layers(3)
            verify_world(root, pixels)
        except RuntimeError as error:
            pending.append(str(error))
            print("world failed", error, flush=True)
        save(profile, "PhotoSigned")
        native_menu(False, swap=True)
        require(stored()[0] == signed, "An unarmed appearance menu changed the original")
        load("PhotoEmpty")
        require(wire.script(DRAFT, 4) == "0", "Old draft survived load")
        request(3, -4)
        card_fixture.layers(0)
        native_menu(swap=True)
        request(2, 2)
        other, alternate = stored()
        require(other != signed, "A second signature reused the first portrait")
        require(cv2.absdiff(pixels, alternate).mean() > 6, "Expected a visibly different second signature")
        save(profile, "PhotoOther")
        show(root, "HUDMainMenu", 3, alternate)
        load("PhotoSigned")
        require(stored()[0] == signed, "Signed bytes changed after reload")
        if not pending:
            card_fixture.layers(3)
        show(root, "MessageMenu", 3, pixels)
        load("PhotoOther")
        require(stored()[0] == other, "Second character did not recover its own signature")
        card_fixture.layers(0)
        show(root, "HUDMainMenu", 3, alternate)
        require(not pending, "Earlier failures. " + ", ".join(pending))
        print("PASS changed appearance, world layers, empty save, two signatures and both menus", flush=True)
    finally:
        if log.is_file():
            print(log.read_text(errors="replace")[-650:], flush=True)
