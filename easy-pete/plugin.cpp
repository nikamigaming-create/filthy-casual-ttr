#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <string_view>
#include <array>
#include "adapter.hpp"
#include "expression.hpp"
#include "arms.hpp"
#include "../flat_script.hpp"

namespace pete {
using namespace scene;
using std::string_view;
bool active=false;
ULONGLONG retry=0, settleUntil=0;
void* lastRoot=nullptr;
std::filesystem::path trace;
unsigned frames=0;
Performance motion;
Scripts* scripts=nullptr;
Script* load=nullptr;
u32 marker=0;
int previousLine=0;
ULONGLONG lineStart=0;
struct Binding {const char* owner;const char* prop;};
#define RIG(side,part) {"Bip01 " side #part,"FCEP_" #part}
#define SIDE(side,part) {"Bip01 " #side " " #part,"FCEP_" #side #part}
#define LIMBS(side) SIDE(side,Thigh),SIDE(side,Calf),SIDE(side,Foot),SIDE(side,UpperArm),SIDE(side,Forearm),SIDE(side,Hand),SIDE(side,Thumb1),SIDE(side,Finger1),SIDE(side,Finger3)
constexpr Binding bindings[]={RIG("",Head),RIG("",Spine2),RIG("",Pelvis),LIMBS(L),LIMBS(R)};
#undef RIG
#undef SIDE
#undef LIMBS

enum Channel {Head,Torso,ArmL,ArmR,Jaw,Grin,Gaze,BrowL,BrowR,Lids,Count};
constexpr const char* channels[]={"FCEP_Head","FCEP_Spine2","FCEP_LUpperArm","FCEP_RUpperArm",
                                 "FCEP_Jaw","FCEP_Grin","FCEP_Gaze","FCEP_BrowL","FCEP_BrowR","FCEP_Lids"};
static_assert(std::size(channels)==Count);
std::array<Transform,Count> rest{};
bool ready=false;

bool bind(void* root){
    // Let the game's model loader prepare the runtime shader and geometry state.
    auto actor=workshop_native::lookup(referenceId);
    Element result{};
    if(!find(root,"FCEP_Bindings") && load)
        scripts->call(load,nullptr,nullptr,&result,1,actor);
    void* source=find(root,"FCEP_Bindings");
    if(!source){
        if(!trace.empty())std::ofstream(trace/"pete-bind.txt",std::ios::app)<<"no model "<<result.value.number<<"\n";
        return false;
    }
    std::array<void*,std::size(bindings)> owners{},parts{};
    bool ok=!strcmp(name(source),"FCEP_Bindings");
    for(unsigned i=0;ok && i<owners.size();++i){
        owners[i]=find(root,bindings[i].owner);
        parts[i]=find(source,bindings[i].prop);
        ok=owners[i] && parts[i] && parent(parts[i])==source;
    }
    for(unsigned i=0;ok && i<Count;++i){
        auto channel=find(source,channels[i]);
        if(!channel)ok=false;
        else rest[i]=local(channel);
    }
    if(ok){
        for(unsigned i=0;i<owners.size();++i){
            moveParent(parts[i],owners[i]);
            update(parts[i]);
        }
        ready=true;
        motion={};
    }
    if(!trace.empty())std::ofstream(trace/"pete-bind.txt",std::ios::app)<<"bind "<<ok<<"\n";
    return ok;
}

bool starts(string_view text,string_view prefix){return text.substr(0,prefix.size())==prefix;}
void concealBody(void* root){
    // Never touch the actor, his AI, equipment records, collision or skeleton.
    // FaceGen continues to evaluate the original mouth beneath the shell.
    auto hide=[&](void* n,unsigned depth){
        if(!depth)return true;
        string_view key=name(n);
        if(starts(key,"FCEP_") || key=="Weapon")return false;
        if((depth==1 && (starts(key,"UpperBody ") || starts(key,"LeftHand ") ||
                        starts(key,"RightHand ") || starts(key,"Headband ") || starts(key,"Head "))) ||
           (starts(key,"FaceGen") && query(n,6))){
            flags(n)|=1u;
            return false;
        }
        return true;
    };
    walk(root,hide);
}

Transform bend(Transform pose,float pitch,float roll){
    const float a=std::cos(pitch),b=std::sin(pitch),c=std::cos(roll),d=std::sin(roll);
    for(auto& row:pose.r){
        const float x=row[0],y=row[1],z=row[2];
        row[0]=x*c-z*d;
        row[1]=y*a+(x*d+z*c)*b;
        row[2]=-y*b+(x*d+z*c)*a;
    }
    return pose;
}
void perform(void* root){
    auto now=GetTickCount64();
    // Wait briefly after a fresh 3D root appears (e.g. MoveTo across cells)
    // so Gamebryo finishes scenegraph/fade-node setup before AttachModel + reparenting.
    if(root!=lastRoot){
        lastRoot=root;
        ready=false;
        settleUntil=now+600;
        return;
    }
    if(now<settleUntil)return;
    // Loading a cell may yield either a fresh skeleton or one with the JIP
    // model already loaded at its anchor. Bind both, only once per skeleton.
    auto head=find(root,"FCEP_Head");
    if(!head || !parent(head) || strcmp(name(parent(head)),"Bip01 Head")){
        ready=false;
        if(now<retry)return;
        if(!bind(root)){retry=now+1000;return;}
    }
    if(!ready)return;
    void* controls[Count]{};
    for(unsigned i=0;i<Count;i++){
        controls[i]=find(root,channels[i]);
        if(!controls[i])return;
    }
    auto teeth=find(root,"FaceGenTeethLower");
    auto mouth=find(root,"FaceGenMouth");
    std::vector<Box> lower,lips;
    boxes(teeth,lower);
    boxes(mouth,lips);
    const float toothZ=lower.empty()?1.36f:lower.front().lo.z;
    const float width=lips.empty()?4.26f:lips.front().hi.x-lips.front().lo.x;
    auto e=motion.update(double(now)*.001,toothZ,width);
    int line=currentLine(marker);
    if(line!=previousLine){lineStart=now;previousLine=line;}
    float elapsed=float(now-lineStart)*.001f-.21f;
    auto beat=line==2?Tap::at(elapsed):Tap{};
    e.pitch+=.026f*beat.contact-.036f*beat.reach;
    e.tilt-=.058f*beat.reach;
    concealBody(root);
    for(unsigned i=0;i<Count;++i)local(controls[i])=rest[i];
    auto pose=[&](Channel i)->Transform&{return local(controls[i]);};
    pose(Jaw).p.z-=.91f*e.jaw;
    pose(Jaw).scale+=.024f*e.wide;
    pose(Grin).p.z+=.1f*e.wide;
    pose(Grin).scale+=.019f*e.wide;
    pose(Gaze).p.x+=e.glance;
    pose(Gaze).p.z+=e.gaze;
    const float lowerBrow=.52f*e.blink+.19f*e.wide+.96f*e.laugh;
    pose(BrowL).p.z+=e.brow-lowerBrow;
    pose(BrowR).p.z-=e.brow+lowerBrow;
    pose(Lids).scale=e.blink>.58f?1.f:.001f;
    pose(Head)=bend(rest[Head],e.pitch,e.tilt);
    for(auto c:{Head,Torso,ArmL,ArmR}){
        float distance=e.lift*(c==Head?.92f:c==Torso?.74f:1.f);
        auto& t=pose(c);
        t.p=t.p+rotate(rest[c],{0,0,distance});
        update(controls[c]);
    }
    auto body=world(controls[Torso]);
    animateArm(root,body,false,beat,e.laugh);
    animateArm(root,body,true,beat,e.laugh);
    if(!trace.empty() && frames++<36000){
        if(frames==5){
            std::ofstream nodes(trace/"pete-nodes.txt");
            auto dump=[&](void* n,unsigned depth){
                auto t=world(n);
                if(starts(name(n),"FCEP_") || starts(name(n),"Bip01") || depth==1)
                    nodes<<std::string(depth,' ')<<name(n)<<" "<<std::hex<<flags(n)<<std::dec<<" "<<t.p.x<<" "<<t.p.y<<" "<<t.p.z<<" "<<t.scale<<"\n";
                return true;
            };
            walk(root,dump);
        }
        LARGE_INTEGER stamp;QueryPerformanceCounter(&stamp);
        std::ofstream out(trace/"pete-speech.csv",std::ios::app);
        out<<stamp.QuadPart<<','<<toothZ<<','<<width<<','<<e.jaw<<','<<e.blink<<','<<e.lift<<','<<e.tilt
           <<','<<e.laugh<<','<<line<<','<<beat.contact<<','<<beat.reach<<'\n';
    }
}
void __cdecl message(Message* m) {
    if(m->type==DeferredInit){
        auto host=GetModuleHandleW(L"TTWVR.dll");
        // Flat he needs nothing else. In the headset only the known builds will do.
        if(!host)flat::watchWorld();
        active=!host || build_adapter::fieldBuild(build_adapter::identifyTTWVR(host));
        if(active)load=scripts->compile(R"(ref actor
begin function {actor}
    SetFunctionValue (AttachModel actor 3 "FilthyCasual\EasyPeasy\Prospector.nif")
end)");
        if(active && load){
            auto resolve=scripts->expression("GetFormFromMod \"FCEasyPeasy.esp\" \"000808\"");
            Element key{};
            if(resolve && scripts->call(resolve,nullptr,nullptr,&key,0) && key.type==2 && isMarker(key.value.form))
                marker=key.value.form->id;
        }
        active=active && load && marker;
        wchar_t dir[MAX_PATH]{};
        DWORD length=GetEnvironmentVariableW(L"FC_PETE_QA_DIR",dir,MAX_PATH);
        if(length && length<MAX_PATH) {
            trace=dir;
            std::ofstream(trace/"pete-host.txt")<<GetCurrentProcessId()<<" "<<active;
        }
    }
    if(flat::follow(m)==flat::Life::Ended){
        retry=0;
        settleUntil=0;
        lastRoot=nullptr;
        ready=false;
        motion={};
        previousLine=0;
    }
    if(active && flat::loaded && m->type==MainLoop){
        if(auto root=actorRoot())perform(root);
        else{lastRoot=nullptr;ready=false;}
    }
}
}
extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){
    *info={1,"FC Easy Peasy Robot",1};
    return !nvse->isEditor && nvse->runtime==0x040020D0 && nvse->version>=6 && pete::knownGame();
}
extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* nvse){
    pete::scripts=static_cast<Scripts*>(nvse->queryInterface(6));
    if(!pete::scripts)return false;
    flat::scripts=pete::scripts;
    auto messages=static_cast<Messaging*>(nvse->queryInterface(2));
    return messages && messages->listen(nvse->getPluginHandle(),"NVSE",pete::message);
}
