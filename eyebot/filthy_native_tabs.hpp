#pragma once
#include "pipboy_gesture.hpp"

namespace eyebot::native_tabs {

// TTR 1.1.7 has separate selectors for the world Pip-Boy and the worn screen.
// Attach to the already-qualified tab gesture in each selector. TTR retains
// its next/previous and page gestures before and after the fourth category.
#include "native_tab_layout.hpp"
inline const TabLayout* offsets{};
inline unsigned char* ttr{};
inline std::atomic<int> fullMenu{}, request{};
constexpr int enterWorn=1,changeWornPage=2,enterFull=3,previousWornPage=4,exitWornBase=10,exitFullBase=20;
enum class Selection { Stock, WornFilthy, FullFilthy };
inline std::atomic<Selection> selection{Selection::Stock};
inline std::atomic_bool wornAvailable{};
inline PipboyGesture gesture;
// Keep the request published while the main loop opens or closes the page.
struct PendingTransition {
    const int value=request.load();
    ~PendingTransition(){
        int expected=value;
        if(value)request.compare_exchange_strong(expected,0);
    }
};
inline bool ownsWornInput(){
    const int pending=request.load();
    return selection==Selection::WornFilthy||pending==enterWorn||pending==changeWornPage||pending==previousWornPage||
        (pending>=exitWornBase&&pending<exitWornBase+3);
}
inline bool ownsFullInput(){
    const int pending=request.load();
    return selection==Selection::FullFilthy||pending==enterFull||(pending>=exitFullBase&&pending<exitFullBase+3);
}
inline bool ownsDataPanel(){
    return fullMenu==full_page::dataCategory && selection==Selection::FullFilthy;
}
inline std::atomic_bool installed{false};
constexpr int fullCategories[]{1003,1002,1023};
constexpr int wornCategories[]{1,0,2};
constexpr int filthyWornCategory = 3;
inline int previousWornCategory = 2;

inline int wornCategory() {
    return reinterpret_cast<int(__cdecl*)()>(ttr+offsets->getWorn)();
}

inline void setWornCategory(int target) {
    reinterpret_cast<void(__cdecl*)(int)>(ttr+offsets->setWorn)(target);
}

inline void leaveWorn() {
    if(installed && wornCategory()==filthyWornCategory) setWornCategory(previousWornCategory);
}

using PagePainter = void (*)(uint32_t*, int, int);
inline PagePainter paintFilthy = nullptr;

inline void __cdecl drawWornPage(void* owner,uint32_t* pixels,int width,int height,void* theme) {
    if(wornCategory()==filthyWornCategory && paintFilthy && pixels && width==512 && height==384) {
        paintFilthy(pixels,width,height);
        return;
    }
    reinterpret_cast<void(__cdecl*)(void*,uint32_t*,int,int,void*)>(ttr+offsets->paint)(owner,pixels,width,height,theme);
}

inline int indexOf(const int (&categories)[3],int value){
    for(int i=0;i<3;++i)if(categories[i]==value)return i;
    return -1;
}
inline void requestFullExit(int target){
    const int index=indexOf(fullCategories,target);
    int idle=0;
    if(index>=0)request.compare_exchange_strong(idle,exitFullBase+index);
}

inline bool route(const int (&categories)[3],int current,int target,bool selected,int exitBase){
    const int from=indexOf(categories,current),to=indexOf(categories,target);
    if(from<0||to<0||from==to)return false;
    const bool next=(from+1)%3==to;
    if(request.load()!=0)return true;
    if(selected){
        request=exitBase+(next?0:2);
        return true;
    }
    if((next&&from==2)||(!next&&from==0)){
        request=exitBase==exitWornBase?enterWorn:enterFull;
        return true;
    }
    return false;
}

// TTR checks a closed list to decide whether to submit its full-size surface.
inline bool __cdecl categoryVisible(int category){
    if(category!=full_page::id)
        return reinterpret_cast<bool(__cdecl*)(int)>(ttr+offsets->visible)(category);
    auto manager=full_page::gameRoot();
    if(!manager || !full_page::root || full_page::registered(category)!=full_page::root)return false;
    auto stack=&scene::field<int>(manager,0x114);
    return std::find(stack,stack+10,category)!=stack+10;
}
inline bool __cdecl lastVisiblePipboyCategory(int original){
    return categoryVisible(original) || categoryVisible(full_page::id);
}
inline bool removePriorCategory(int previous){
    auto tracked=scene::field<int>(ttr,offsets->owned);
    if(tracked==previous)return reinterpret_cast<bool(__cdecl*)(const char*,bool)>(ttr+offsets->remove)("FILTHY",false);
    if(tracked)return false;
    return reinterpret_cast<int(__thiscall*)(void*,int,bool)>(0x714FD0)(full_page::gameRoot(),previous,false)>=0;
}
inline void publishFullCategory(){
    scene::field<int>(ttr,offsets->pending)=0;
    scene::field<int>(ttr,offsets->owned)=full_page::id;
    reinterpret_cast<void(__cdecl*)(int,const char*)>(ttr+offsets->publish)(full_page::id,"FILTHY");
}
inline void restoreActiveData(){
    if(!full_page::dataHidden)return;
    // TTR clears the previous owner before setting its pending category.
    // Restoring sooner can leave the map painted over the previous menu.
    const auto owned=scene::field<int>(ttr,offsets->owned);
    const auto pending=scene::field<int>(ttr,offsets->pending);
    if(owned==full_page::dataCategory || (!owned && pending==full_page::dataCategory))
        full_page::restoreStockData();
}
inline void __cdecl switchFull(int target,bool byTab){
    const int current=fullMenu.load();
    if(byTab && ownsDataPanel())return; // The host's grip edge supplies the actual hand.
    if(byTab && current==full_page::id){
        if(target==fullCategories[2] || target==fullCategories[0])
            requestFullExit(target==fullCategories[2]?fullCategories[0]:fullCategories[2]);
        return;
    }
    if(byTab&&current&&route(fullCategories,current,target,selection==Selection::FullFilthy,exitFullBase))return;
    reinterpret_cast<void(__cdecl*)(int,bool)>(ttr+offsets->switchCategory)(target,byTab);
}

inline void __cdecl switchFullFromStockTab(int target,bool byTab){
    // The stock tab click can arrive after FILTHY has replaced the visible
    // tabs. The separately qualified category grip still uses switchFull.
    if(ownsFullInput()){
        if(ownsDataPanel())requestFullExit(target);
        return;
    }
    reinterpret_cast<void(__cdecl*)(int,bool)>(ttr+offsets->switchCategory)(target,byTab);
}

// TTR chooses between its worn Pip-Boy and the wrist HUD here. A qualified
// tab gesture comes from TTR directly, independent of compositor layers.
inline bool wornPipboyActive(){
    return installed&&scene::field<int>(ttr,offsets->mode)==1;
}

// TTR 1.1.7 samples its navigation predicate at 0x13C9D9. This is the
// same result tested before the stock Stats, Items and Data input dispatch.
inline bool wornNavigationActive(){
    return installed && scene::field<unsigned char>(ttr,offsets->navigation)!=0;
}

inline void __cdecl switchWorn(int target){
    if(wornAvailable&&wornPipboyActive()){
        const int current=wornCategory();
        // For an extended category the three-way stock iterator computes
        // its target as if starting at STATS. Decode the two grip directions.
        if(current==filthyWornCategory){
            if(!request && target==wornCategories[1])request=exitWornBase;
            else if(!request && target==wornCategories[2])request=exitWornBase+2;
            return;
        }
        if(route(wornCategories,current,target,false,exitWornBase)){
            if(request==enterWorn){
                previousWornCategory=current;
                setWornCategory(filthyWornCategory);
            }
            return;
        }
    }
    reinterpret_cast<void(__cdecl*)(int)>(ttr+offsets->setWorn)(target);
}

// TTR calls this branch for a grip edge without its category modifier.
// Its Data page handler can open the map, so a selected FILTHY owns the
// entire page event, even when the optional Eyebot page is unavailable.
inline bool __cdecl switchWornPage(int direction){
    if(wornPipboyActive() && ownsWornInput()){
        int expected=0;
        return direction!=0&&selection==Selection::WornFilthy&&wornPipboyActive()&&
            request.compare_exchange_strong(expected,direction>0?changeWornPage:previousWornPage);
    }
    return offsets->wornPage && reinterpret_cast<bool(__cdecl*)(int)>(ttr+offsets->wornPage)(direction);
}

inline void __cdecl dispatchWornData(void* screen,void* input,bool activate,bool secondary,bool left,bool right){
    // The two categories share a dispatch site. The stock DATA handler
    // can promote a long activation on a quest to the Map independently of
    // the grip-page handler. The page owner handles the events in FILTHY.
    if(wornPipboyActive() && (wornCategory()==filthyWornCategory || ownsWornInput()))return;
    reinterpret_cast<void(__cdecl*)(void*,void*,bool,bool,bool,bool)>(ttr+offsets->dispatch)
        (screen,input,activate,secondary,left,right);
}

inline void finishExit(int transition,bool onArm,int full){
    if(transition>=exitWornBase&&transition<exitWornBase+3&&onArm){
        const int target=wornCategories[transition-exitWornBase];
        if(target!=reinterpret_cast<int(__cdecl*)()>(ttr+offsets->getWorn)())
            reinterpret_cast<void(__cdecl*)(int)>(ttr+offsets->setWorn)(target);
    }else if(transition>=exitFullBase&&transition<exitFullBase+3&&full){
        const int target=fullCategories[transition-exitFullBase];
        if(target!=full)reinterpret_cast<void(__cdecl*)(int,bool)>(ttr+offsets->switchCategory)(target,true);
    }
}

inline void __cdecl drawWornLights(void* model){
    reinterpret_cast<void(__cdecl*)(void*)>(ttr+offsets->lights)(model);
    if(selection!=Selection::WornFilthy||!wornPipboyActive()||!model)return;
    // These are the same three scene nodes TTR just published. Use the
    // native recursive cull setter so render flags follow the active tab.
    const auto cull=reinterpret_cast<void(__fastcall*)(void*,void*,bool)>(0x450F90);
    if(offsets->nodes){
        auto stock=reinterpret_cast<void**>(ttr+offsets->nodes);
        for(int i=0;i<3;++i)if(stock[i]&&!(scene::field<unsigned>(stock[i],0x30)&1u))
            cull(stock[i],nullptr,true);
    }else{
        static constexpr const char* names[3]={"StatsGlow","ItemsGlow","DataGlow"};
        for(auto name:names)if(auto node=scene::find(model,name);node&&!(scene::field<unsigned>(node,0x30)&1u))
            cull(node,nullptr,true);
    }
}


// The release build calls the two-argument game visibility predicate in
// place. Its second argument is always false (checked in the adapter).
inline bool __cdecl inlineVisible(int category,bool){
    return categoryVisible(category);
}
inline bool __cdecl inlineLast(){
    return lastVisiblePipboyCategory(tabs_130::lastCategory);
}
inline bool __cdecl consumePage(int direction){
    if(!wornPipboyActive())return false;
    // 1.3.1 can still classify a grip as a page turn when the trigger
    // first crosses its threshold in the same sample. Use the same category
    // selector as a trigger held first. No grip event is synthesized.
    if(offsets==&tabs131 && wornAvailable && wornNavigationActive() &&
       gesture.newTrigger(GetTickCount64()) && !request && (direction==1 || direction==-1)){
        const int current=wornCategory();
        const int from=current==filthyWornCategory?0:indexOf(wornCategories,current);
        if(from>=0){
            switchWorn(wornCategories[(from+direction+3)%3]);
            return true;
        }
    }
    if(!ownsWornInput())return false;
    switchWornPage(direction);
    return true;
}
inline unsigned char *nativePage{}, *nativeHaptic{};
// Restore the direction from SETNE exactly as the displaced LEA did. The
// stock path stores EAX before reading the clock and testing its category.
// FILTHY consumes the edge and rejoins the native haptic and input tail.
__declspec(naked) static void inlinePage(){
    __asm {
        lea eax, [eax*2-1]
        push ecx
        push edx
        push eax
        push eax
        call consumePage
        add esp, 4
        test al, al
        pop eax
        pop edx
        pop ecx
        jnz handled
        jmp dword ptr [nativePage]
    handled:
        jmp dword ptr [nativeHaptic]
    }
}

inline void install(PagePainter painter){
    if(installed)return;
    auto host=GetModuleHandleW(L"TTWVR.dll");
    const auto build=build_adapter::identifyTTWVR(host);
    if(build==build_adapter::TtrBuild::V117)offsets=&tabs117;
    else if(build==build_adapter::TtrBuild::V120)offsets=&tabs120;
    else if(build==build_adapter::TtrBuild::V130)offsets=&tabs130;
    else if(build==build_adapter::TtrBuild::V130h4)offsets=&tabs130h4;
    else if(build==build_adapter::TtrBuild::V131)offsets=&tabs131;
    else return;
    ttr=reinterpret_cast<unsigned char*>(host);
    const bool inlined=build_adapter::is13(build);
    const auto sites=offsets==&tabs131?tabs_130::v131:offsets==&tabs130h4?tabs_130::h4:tabs_130::h2;
    enum class Kind{Call,Immediate,Block,Jump};
    struct Patch{
        unsigned offset,original;
        uintptr_t replacement;
        DWORD protection;
        unsigned char* base=ttr;
        Kind kind=Kind::Call;
        size_t length=5;
        unsigned char* site() const{return reinterpret_cast<unsigned char*>(reinterpret_cast<uintptr_t>(base)+offset);}
    };
    // Stock routes 0 to inventory, 1 to stats and 2 to DATA. Route 3 to
    // our category-aware dispatcher as well. Verify the entire comparison.
    const unsigned char inputBranch[]{0x83,0xf8,0x02,0x75,0x15};
    if(inlined ? !tabs_130::verified(ttr,*offsets,sites) : std::memcmp(ttr+offsets->branch,inputBranch,sizeof(inputBranch)))return;
    Patch patches[]{
        {0xA1F188,0x707990,reinterpret_cast<uintptr_t>(&full_page::create),0,nullptr},
        {offsets->visibleCall,offsets->visible,reinterpret_cast<uintptr_t>(&categoryVisible),0},
        {offsets->publishCall,offsets->visible,reinterpret_cast<uintptr_t>(&categoryVisible),0},
        {offsets->lastVisibleCall,offsets->visible,reinterpret_cast<uintptr_t>(&lastVisiblePipboyCategory),0},
        {offsets->paintCall,offsets->paint,reinterpret_cast<uintptr_t>(&drawWornPage),0},
        {offsets->switchCall,offsets->switchCategory,reinterpret_cast<uintptr_t>(&switchFull),0},
        {offsets->stockTabCall,offsets->switchCategory,reinterpret_cast<uintptr_t>(&switchFullFromStockTab),0},
        {offsets->wornCall,offsets->setWorn,reinterpret_cast<uintptr_t>(&switchWorn),0},
        {offsets->wornPageCall,offsets->wornPage,reinterpret_cast<uintptr_t>(&switchWornPage),0},
        {offsets->dispatchCall,offsets->dispatch,reinterpret_cast<uintptr_t>(&dispatchWornData),0},
        {offsets->lightsCall,offsets->lights,reinterpret_cast<uintptr_t>(&drawWornLights),0}
    };
    if(inlined){
        // Two MOV EAX,imm32 sites keep their original CALL EAX and cleanup.
        for(unsigned i : {1u,2u}){
            patches[i].kind=Kind::Immediate;
            patches[i].replacement=reinterpret_cast<uintptr_t>(&inlineVisible);
        }
        // Replace both pushes, the call and cleanup. Leave TEST AL,AL.
        patches[3].kind=Kind::Block;
        patches[3].length=12;
        patches[3].replacement=reinterpret_cast<uintptr_t>(&inlineLast);
        patches[8].kind=Kind::Jump;
        patches[8].length=7;
        patches[8].replacement=reinterpret_cast<uintptr_t>(&inlinePage);
        nativePage=ttr+sites.pageResume;
        nativeHaptic=ttr+sites.haptic;
    }
    for(const auto& patch:patches){
        if(patch.kind!=Kind::Call)continue; // Already checked as complete blocks.
        const auto site=patch.site();
        uint32_t displacement;
        std::memcpy(&displacement,site+1,sizeof(displacement));
        if(*site!=0xE8||patch.offset+5+displacement!=patch.original)return;
    }
    size_t protectedCount=0;
    for(auto& patch:patches){
        if(!VirtualProtect(patch.site(),patch.length,PAGE_EXECUTE_READWRITE,&patch.protection))break;
        ++protectedCount;
    }
    DWORD branchProtection;
    auto branch=ttr+offsets->branch+(inlined?7:3);
    if(protectedCount==std::size(patches) && VirtualProtect(branch,1,PAGE_EXECUTE_READWRITE,&branchProtection)){
        paintFilthy=painter;
        *branch=0x72; // jb: inventory alone takes the lower branch.
        FlushInstructionCache(GetCurrentProcess(),branch,1);
        DWORD ignored;
        VirtualProtect(branch,1,branchProtection,&ignored);
        for(const auto& patch:patches){
            const auto site=patch.site();
            const auto operand=uint32_t(patch.kind==Kind::Immediate ? patch.replacement :
                                        patch.replacement-reinterpret_cast<uintptr_t>(site+5));
            if(patch.length>5){
                site[0]=patch.kind==Kind::Jump?0xE9:0xE8;
                std::memset(site+5,0x90,patch.length-5);
            }
            std::memcpy(site+1,&operand,sizeof(operand));
            FlushInstructionCache(GetCurrentProcess(),site,patch.length);
        }
        installed=true;
    }
    for(size_t n=protectedCount;n>0;--n){
        const auto& patch=patches[n-1];
        DWORD ignored;
        VirtualProtect(patch.site(),patch.length,patch.protection,&ignored);
    }
}

} // namespace eyebot::native_tabs
