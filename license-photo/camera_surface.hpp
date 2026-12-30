#pragma once
#include "photo_adapter.hpp"

namespace desk_optics {
struct Mask {
    void* leaf = nullptr;
    bool hidden = false;

    void reset() {
        if (!leaf) return;
        auto& flags = scene::field<unsigned>(leaf, 0x30);
        flags = (flags & ~1u) | unsigned(hidden);
        scene::release(leaf);
        leaf = nullptr;
    }
    void hide(void* object) {
        if (leaf != object) {
            reset();
            if (!object) return;
            leaf = object;
            scene::retain(leaf);
            hidden = scene::field<unsigned>(leaf, 0x30) & 1u;
        }
        if (leaf) scene::field<unsigned>(leaf, 0x30) |= 1u;
    }
};

class Hood {
    static constexpr const char* surround[] = {
        "NV_Reflectron:0", "NV_Reflectron:1", "NV_Reflectron:2", "Object03:1",
        "SexBtn:0", "RaceBtn:0", "FaceBtn:0", "BodyBtn:0",
        "SexGlow:0", "RaceGlow:0", "FaceGlow:0", "BodyGlow:0"
    };
    Mask masks[std::size(surround)];
    void* current = nullptr;
    void* hood = nullptr;
    void* cloth = nullptr;
    Script* shade = nullptr;
    Script* cabinet = nullptr;
    Script* attach = nullptr;
    ULONGLONG retry = 0;

    void* load() {
        if (!cabinet || !attach) return nullptr;
        Element ref;
        const bool good = flat::call(cabinet, ref) && ref.type == 2 && ref.value.form;
        auto root = scene::root(good ? ref.value.form : nullptr);
        auto model = scene::find(root, "FCDispatchHood");
        if (root && !model) {
            flat::number(attach, ref.value.form);
            model = scene::find(root, "FCDispatchHood");
        }
#ifdef FC_LICENSE_STUDIO
        // The stereo compositor keys dark pixels into the room. Fold a
        // physical dark cloth across the keys behind the open finder.
        if (root && model && shade) {
            cloth = scene::find(root, "FCDispatchShade");
            if (!cloth) {
                flat::number(shade, ref.value.form);
                cloth = scene::find(root, "FCDispatchShade");
            }
            scene::retain(cloth);
            if (cloth) scene::update(cloth);
        }
#endif
        flat::release(ref);
        return model;
    }
public:
    void prepare() {
#ifdef FC_LICENSE_STUDIO
        shade = flat::compile("dark cloth", R"(ref rCamera
begin function {rCamera}
 SetFunctionValue (AttachModel rCamera 3 "OpenNV\DispatchShade.nif")
end)");
#endif
        cabinet = flat::compile("camera", R"(GetFormFromMod "OpenNV.esp" "000A61")", true);
        attach = flat::compile("viewfinder", R"(ref rCamera
begin function {rCamera}
 SetFunctionValue (AttachModel rCamera 3 "OpenNV\DispatchHood.nif")
end)");
    }
    void reset() {
        for (auto& m : masks) m.reset();
        if (hood) {
            if (scene::parent(hood)) scene::moveParent(hood, nullptr);
            scene::release(hood);
            hood = nullptr;
        }
        if (cloth) {
            if (scene::parent(cloth)) scene::moveParent(cloth, nullptr);
            scene::release(cloth);
            cloth = nullptr;
        }
        current = nullptr;
        retry = 0;
    }
    void show(int page) {
        void* ui = *reinterpret_cast<void**>(0x11D8A80);
        if (!ui) return;
        void* panel = scene::field<void*>(ui, 0x16C);
        auto menus = *reinterpret_cast<void***>(0x11F350C);
        if (!panel || !menus || !menus[35] || scene::field<void*>(panel, 0x18) != menus[35]) return;
        auto screen = scene::field<void*>(panel, 4);
        if (!screen || strcmp(scene::name(screen), "Screen:0")) return;
        auto root = scene::find(scene::field<void*>(ui, 0x94), "NV_Reflectron");
        if (!root || scene::find(root, "Screen:0") != screen) return;
        if (root != current) {
            const auto now = GetTickCount64();
            if (now < retry) return;
            reset();
            retry = now + 1500;
            hood = load();
            if (!hood) return;
            scene::retain(hood);
            scene::moveParent(hood, root);
            // The same viewfinder is nearer the viewer in stereo. Use
            // the current optical centre rather than a fixed focal distance.
            const auto t = scene::world(root);
            scene::Transform wanted{{{0,1,0},{0,0,1},{1,0,0}}, t.p, t.scale*.2f};
            if (!scene::setWorld(hood, wanted)) {
                reset();
                return;
            }
            current = root;
            flat::log("Camera active. Page %d, shade %d.", page, !!cloth);
        }
        int i = 0;
        for (auto key : surround) masks[i++].hide(scene::find(root, key));
        for (int k = 0; k < 4; ++k) {
            char key[] = "FCDispatchHood:3:0";
            key[15] = char('3' + k);
            if (auto lamp = scene::find(hood, key)) {
                auto& flags = scene::field<unsigned>(lamp, 0x30);
                flags = (flags & ~1u) | unsigned(k != page);
            }
        }
    }
};
inline Hood hood;
}
