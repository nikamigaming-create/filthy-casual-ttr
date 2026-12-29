// Keep a signed image tied to the driver's co-save, independent of later changes to the actor.
#include "../flat_script.hpp"
#include "photo_adapter.hpp"
#include "camera_surface.hpp"
#ifdef FC_LICENSE_STUDIO
#include "studio.hpp"
#include "studio_face.hpp"
#endif

namespace license_photo {
namespace {
using flat::compile;
using flat::log;
using flat::number;

struct Calls {
    Script *ask, *clear, *state, *race, *dialog, *count, *read, *write, *erase, *hudFile, *messageFile, *page;

    bool prepare() {
        desk_optics::hood.prepare();
        ask = compile("photo command", R"(player.AuxVarGetFlt "*FCLPhoto")", true);
        clear = compile("acknowledge", R"(begin function {}
 player.AuxVarSetFlt "*FCLPhoto" 0
end)");
        state = compile("photo state", R"(int code
begin function {code}
 player.AuxVarSetFlt "*FCLPhotoState" code
end)");
        race = compile("appearance", "MenuMode 1036", true);
        dialog = compile("message", "MenuMode 1001", true);
        page = compile("appearance page", R"(GetUIFloat "RaceSexMenu/user0")", true);
        hudFile = compile("HUD tile", R"(GetUIString "HUDMainMenu/FCVaultLicense/Portrait/filename")", true);
        messageFile = compile("message tile", R"(GetUIString "MessageMenu/FCVaultLicense/Portrait/filename")", true);
        count = compile("photo parts", R"(player.AuxVarSize "_FCLPhotoData")", true);
        read = compile("read photo", R"(int slotNumber
begin function {slotNumber}
 SetFunctionValue (player.AuxVarGetStr "_FCLPhotoData" slotNumber)
end)");
        write = compile("write photo", R"(int slotNumber
string_var photoPart
begin function {slotNumber, photoPart}
 SetFunctionValue (player.AuxVarSetStr "_FCLPhotoData" "$photoPart" slotNumber)
end)");
        erase = compile("clear photo", R"(begin function {}
 player.AuxVarErase "_FCLPhotoData"
end)");
        return ask && clear && state && race && dialog && count && read && write && erase;
    }
} calls{};

struct Album {
    int count() const {
        Element result;
        const int n = flat::call(calls.count, result) && result.type == 1 ? int(result.value.number) : -1;
        flat::release(result);
        return n;
    }
    std::string get(int index) const { return flat::string(calls.read, index); }
    bool put(int index, const std::string& text) const {
        return number(calls.write, index, text.c_str()) == 1;
    }
    bool clear() const {
        number(calls.erase);
        return count() == 0;
    }
} album;

// One pair of dedicated authored GPU surfaces, shared by the world's card
// and its inventory model. Restore their exact stock before crossing saves.
struct Plate {
    UINT width = 0, height = 0;
    ComPtr<IDirect3DTexture9> texture;
    native::Pyramid blank;
    bool drawn = false;

    void reset() {
        if (texture && !native::restore(texture.Get(), blank))
            log("Failed to restore a released card surface.");
        drawn = false;
        texture.Reset();
        blank = {};
    }

    bool mount(const native::Port& target) {
        if (texture.Get() != target.texture) {
            reset();
            if (target.texture) {
                blank = native::stock(target.texture);
                if (!blank.empty()) {
                    width = target.width;
                    height = target.height;
                    texture = target.texture;
                    log("Resident card %ux%u, format %u, %u levels.", width, height, target.format, target.levels);
                }
            }
        }
        return bool(texture);
    }
};

class Printer {
    Script *issued = nullptr, *driver = nullptr, *score = nullptr, *reference = nullptr, *report = nullptr;
    Plate head, stock;
    Details last;
    ULONGLONG next = 0;
    int state = -1;
    int diagnostic = -1;

    void result(int value) {
        if (state == value) return;
        state = value;
        number(report, value);
        if (state) log("Physical license layers %d.", state);
    }

    Details read() const {
        Details details;
        details.driver = flat::string(driver);
        for (int i = 0; i < 7; ++i)
            details.scores[i] = int(number(score, i));
        return details;
    }

    void unmount() {
        head.reset();
        stock.reset();
        last = {};
    }

public:
    void prepare() {
        issued = compile("issued license", R"(player.AuxVarGetFlt "_FCLIssued")", true);
        driver = compile("signed name", R"(player.AuxVarGetStr "_FCLName")", true);
        score = compile("signed score", R"(int scoreIndex
begin function {scoreIndex}
 SetFunctionValue (player.AuxVarGetFlt "_FCLScores" scoreIndex)
end)");
        reference = compile("card in tray", R"(GetFormFromMod "OpenNV.esp" "000A52")", true);
        report = compile("printed layers", R"(int layers
begin function {layers}
 player.AuxVarSetFlt "*FCLPrintState" layers
end)");
    }

    void reset() {
        unmount();
        state = -1;
        diagnostic = -1;
        next = 0;
    }

    void begin() {
        reset();
        result(0);
    }

    void update(ULONGLONG now, const Image& signature) {
        if (now < next || !signature.valid()) return;
        next = now + (state == 3 ? 1000 : 300);
        if (number(issued) != 1) {
            if (state > 0) unmount();
            result(0);
            return;
        }
        Element ref;
        const bool found = flat::call(reference, ref) && ref.type == 2 && ref.value.form;
        const auto face = native::decal(found ? ref.value.form : nullptr, false);
        const auto paper = native::decal(found ? ref.value.form : nullptr, true);
        flat::release(ref);
        if (head.mount(face) && !head.drawn)
            head.drawn = native::paint(face.texture, signature);

        if (stock.mount(paper)) {
            const auto fields = read();
            if (fields.complete() && (!stock.drawn || fields.driver != last.driver || fields.scores != last.scores)) {
                auto ink = printed(stock.blank.front(), fields, stock.width, stock.height);
                if (native::print(paper.texture, std::move(ink), stock.width, stock.height)) {
                    stock.drawn = true;
                    last = fields;
                }
            }
        }
        const int decalStage = face.stage ? face.stage : !head.texture ? 9 : head.drawn ? 0 : 10;
        const int printStage = paper.stage ? paper.stage : !stock.texture ? 9 : stock.drawn ? 0 : 10;
        const int stage = 100 * decalStage + printStage;
        if (diagnostic != stage) {
            diagnostic = stage;
            if (stage) log("Physical card stages %d and %d. Photo %ux%u format %u levels %u, "
                           "print %ux%u format %u levels %u.", decalStage, printStage, face.width, face.height,
                           face.format, face.levels, paper.width, paper.height, paper.format, paper.levels);
        }
        result((head.drawn ? 1 : 0) | (stock.drawn ? 2 : 0));
    }
} printer;

// Only a request made by the license script may sample the appearance menu.
// PreLoadGame, NewGame and a return to the main menu release every cached pixel.
class Portrait {
    Image draft;
    Image signedPhoto;
    native::CursorFrame cursor;
    Image presented;
    int currentPage = 0;
    ComPtr<IDirect3DTexture9> visible;
    bool armed = false;
    bool inMenu = false;
    int display = 0;
    int status = 0;
    ULONGLONG nextFrame = 0;
    ULONGLONG deadline = 0;

    void report(int code) {
        status = code;
        number(calls.state, code);
    }

    void unpaint() {
        if (visible) {
            native::paint(visible.Get(), {});
            visible.Reset();
        }
    }
    void close() {
        desk_optics::hood.reset();
        cursor.restore();
        presented = {};
        unpaint();
        display = 0;
    }
    int resting() const { return draft.valid() ? 1 : signedPhoto.valid() ? 2 : 0; }

    void signDraft() {
        if (!draft.valid()) {
            report(signedPhoto.valid() ? 2 : -2);  // a text-only correction keeps the original
            return;
        }
        const auto record = pack(draft);
        auto decoded = unpack(record);
        if (!decoded.valid() || !sign(album, record)) {
            log("Failed to sign portrait. %u encoded characters.", unsigned(record.size()));
            report(-3);
            return;
        }
        signedPhoto = std::move(decoded);
        draft = {};
        log("Signed portrait. %u characters in %d parts.", unsigned(record.size()), album.count());
        report(2);
    }

    void command(int request, ULONGLONG now) {
        number(calls.clear);
        if ((request == 3 || request == 5) && request == display) return;
        close();
        armed = false;
        inMenu = false;
        switch (request) {
        case 1:
            draft = {};
            armed = true;
            deadline = now + 20000;
            report(0);
            break;
        case 2:
            signDraft();
            if (status == 2) printer.begin();
            break;
        case 3:
        case 5:
            if (!(request == 3 ? signedPhoto : draft).valid()) {
                report(-4);
                return;
            }
            display = request;
            deadline = now + 3000;
            report(0);
            break;
        case 4:
            draft = {};
            report(resting());
            break;
        default:
            report(-1);
        }
    }

    void sample(ULONGLONG now) {
        // Restore before checking any exit path. The pixels of the completed
        // render still contain the face without the game cursor.
        const bool transparent = cursor.transparent();
        const bool prepared = cursor.restore();
        Image frame = std::move(presented);
        if (!number(calls.race)) {
            desk_optics::hood.reset();
            if (!inMenu && now < deadline) return;
            armed = false;
            inMenu = false;
            if (!draft.valid()) {
                log("No exposed appearance frame.");
                report(-2);
            }
            return;
        }
        const int page = int(number(calls.page));
        desk_optics::hood.show(page);
#ifdef FC_LICENSE_STUDIO
        auto& face = license_studio::face;
        face.update(!inMenu, currentPage != page, page, now, number(calls.dialog) != 0);
#endif
        if (!inMenu) {
            nextFrame = now + 400;  // allow the appearance camera to settle
            inMenu = true;
        } else if (currentPage != page) {
            nextFrame = now + 125;
        }
        currentPage = page;
        if (now < nextFrame || number(calls.dialog)) return;
#ifdef FC_LICENSE_STUDIO
        if (!face.ready(now)) return;
        if (face.usingEye()) {
            nextFrame = now + 125;
            auto shot = face.capture();
            if (shot.valid()) {
                draft = std::move(shot);
                if (status != 1) report(1);
            }
            return;
        }
#endif
        if (!prepared && cursor.prepare()) return;
        // While the arrow is over the face, limit one-frame pauses. Changing
        // a page requests a fresh sample even if the pointer has not moved.
        nextFrame = now + (prepared ? 750 : 125);
        const bool current = frame.valid();
        auto shot = current ? std::move(frame) : native::capture();
        if (!shot.valid()) return;
        draft = std::move(shot);
        if (status != 1) {
            log("Draft sampled. Cursor overlap %d, transparent %d, at present %d.",
                int(prepared), int(transparent), int(current));
            report(1);
        }
    }

    void show(ULONGLONG now) {
        auto port = native::portrait();
        if (port.stage == 4) {
            // Some UI loaders keep only the trait's original relative filename.
            if (native::ourPath(flat::string(calls.hudFile).c_str())) port = native::portrait(3, true);
            else if (native::ourPath(flat::string(calls.messageFile).c_str())) port = native::portrait(0, true);
        }
        if (!port.texture) {
            if (visible) {
                close();
                report(resting());
            } else if (now >= deadline) {
                log("Portrait tile stage %d. %ux%u format %u levels %u.", port.stage, port.width, port.height,
                    port.format, port.levels);
                close();
                report(-10 - port.stage);
            }
            return;
        }
        if (visible.Get() == port.texture) return;
        unpaint();
        if (!native::paint(port.texture, display == 3 ? signedPhoto : draft)) {
            native::paint(port.texture, {});
            close();
            log("Cannot write the menu texture.");
            report(-5);
            return;
        }
        visible = port.texture;
        log("Displayed %s portrait. %ux%u format %u levels %u.", display == 3 ? "signed" : "draft",
            port.width, port.height, port.format, port.levels);
        report(display);
    }

public:
    void reset() {
        printer.reset();
        close();
        draft = {};
        signedPhoto = {};
        armed = false;
        inMenu = false;
        status = 0;
    }

    void begin(bool saved) {
        reset();
        printer.begin();
        number(calls.clear);
        if (saved) {
            const auto bytes = read(album);
            signedPhoto = unpack(bytes);
            if (!signedPhoto.valid() && album.count() != 0) {
                log("Saved portrait is unavailable.");
                report(-6);
                return;
            }
        }
        log("Character ready, signed portrait %s.", signedPhoto.valid() ? "available" : "absent");
        report(resting());
    }

    void present() {
        // No script calls from the render message. The new back buffer is
        // complete here, before the swap chain rotates to an older image.
        if (armed && cursor.pending() && !presented.valid()) presented = native::capture();
    }

    void update() {
        const auto now = GetTickCount64();
        const int request = int(number(calls.ask));
        if (request) command(request, now);
        if (armed) sample(now);
        if (display) show(now);
        printer.update(now, signedPhoto);
    }
};

Portrait portrait;
bool ready = false;

void __cdecl handle(Message* message) {
#ifdef FC_LICENSE_STUDIO
    static bool pending = false;
    if (message->type == DeferredInit) {
        pending = license_studio::requested() && flat::headsetLoaded();
        return;
    }
    if (pending && message->type == MainLoop) {
        const auto simulator = GetModuleHandleW(L"bvr_xrsim32.dll");
        if (!simulator) return;
        pending = false;
        if (!license_studio::matching(simulator)) {
            log("Unrecognized studio runtime. No portrait operations.");
            return;
        }
        flat::watchWorld();
        ready = calls.prepare() && license_studio::face.prepare();
        if (ready) printer.prepare();
        log("Private simulator portrait %s.", ready ? "ready" : "unavailable");
    }
#else
    if (message->type == DeferredInit) {
        if (flat::headsetLoaded()) return;
        flat::watchWorld();
        ready = calls.prepare();
        if (ready) printer.prepare();
        log("Flat license portrait %s.", ready ? "ready" : "unavailable");
        return;
    }
#endif
    if (!ready) return;
    constexpr u32 framePresent = 24;  // xNVSE PluginAPI.h, kMessage_OnFramePresent
    if (message->type == framePresent) {
        if (flat::loaded && message->data && message->len == sizeof(int) && !*static_cast<int*>(message->data))
            portrait.present();
        return;
    }
    const auto life = flat::follow(message);
    if (life == flat::Life::Ended) portrait.reset();
    if (life == flat::Life::Began) portrait.begin(message->type == PostLoadGame);
    if (message->type == MainLoop && flat::loaded) portrait.update();
}
}
}

extern "C" bool NVSEPlugin_Query(const NVSE* nvse, PluginInfo* info) {
    info->infoVersion = 1;
    info->name = "FCLicensePhoto";
    info->version = 1;
    return flat::knownRuntime(nvse);
}

extern "C" bool NVSEPlugin_Load(const NVSE* nvse) {
    return flat::start(nvse, "FCLicensePhoto", license_photo::handle);
}
