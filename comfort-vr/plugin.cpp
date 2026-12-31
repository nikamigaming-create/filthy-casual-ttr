#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <atomic>
#include <fstream>
#include <iomanip>
#include <filesystem>
#include <string>
#include "openxr.h"
#include "openxr_loader_negotiation.h"
#include "../build_adapter.hpp"
#include "../comfort_controls.hpp"
#include "../field_comfort_ipc.hpp"
#include "../profile_settings.hpp"
#include "../height_layer.hpp"
#include "../layer_discovery.hpp"
#include "../nvse_api.hpp"
#include "../nvse_function.hpp"
#include "../empty_bottles.hpp"

namespace {
constexpr char layerName[]="XR_APILAYER_FILTHY_field_comfort";
fc_comfort::Config config;
std::atomic<bool> gameplay{false};
std::atomic<bool> heightEnabled{false};
std::atomic<float> height{0.f};
bool activeBuild=false,loaded=false,adjustHeight=false;
bool hasGrip=false,hasWalking=false,bottles=false;
std::filesystem::path fieldFolder;
Arrays* arrays=nullptr;
Scripts* scripts=nullptr;
Script* menu=nullptr;
std::filesystem::path qaDir;
PFN_xrGetInstanceProcAddr nextProc=nullptr;
PFN_xrCreateAction createAction=nullptr;
PFN_xrDestroyAction destroyAction=nullptr;
PFN_xrGetActionStateFloat readFloat=nullptr;
PFN_xrGetActionStateVector2f readVector=nullptr;
PFN_xrSyncActions syncActions=nullptr;
PFN_xrStringToPath stringToPath=nullptr;
XrPath left=XR_NULL_PATH,right=XR_NULL_PATH;
std::mutex inputLock;
uint64_t syncId=1;
struct Sample {
    uint64_t generation=0;
    XrTime time=0;
    bool active=false,changed=false;
    float x=0,y=0;
    fc_comfort::Grip grip;
    fc_comfort::Walker walk;
};
struct Action {bool grip=false,stick=false; Sample hands[2];};
std::unordered_map<XrAction,Action> actions;

void diagnostic(const std::string& line){
    if(!qaDir.empty()){static std::mutex lock;std::lock_guard<std::mutex> guard(lock);std::ofstream(qaDir/"comfort.log",std::ios::app)<<line<<"\n";}
}
float __cdecl groundHeight(float){return heightEnabled.load()?height.load():0.f;}
void bindDrinks(){
    auto catalog=scripts->expression("GetLoadedTypeArray 47");
    auto model=scripts->compile("ref item\nbegin function {item}\nSetFunctionValue (GetModelPath item)\nend");
    auto bind=scripts->compile("ref useHandler\nref item\nbegin function {useHandler,item}\nSetOnUseAidItemEventHandler useHandler 1 item\nSetFunctionValue 1\nend");
    Element items;
    if(!catalog||!model||!bind||!scripts->call(catalog,nullptr,nullptr,&items,0)||items.type!=4||!items.value.array)return;
    std::unordered_map<unsigned,Script*> handlers;unsigned count=arrays->size(items.value.array),bound=0;
    if(count>100000)return;
    for(unsigned index=0;index<count;++index){
        Element key,item,path;key.type=1;key.value.number=index;
        if(!arrays->get(items.value.array,key,item)||item.type!=2||!item.value.form)continue;
        if(!scripts->call(model,nullptr,nullptr,&path,1,item.value.form)||path.type!=3||!path.value.string)continue;
        auto base=empty_bottles::baseForModel(path.value.string);build_adapter::freeGameString(path.value.string);
        if(!base)continue;
        if(!handlers.count(base)){char name[64];sprintf_s(name,"Field/Return-%08X",base);handlers[base]=fc::nvse::loadFunction(*scripts,name);}
        Element result;
        if(handlers[base]&&scripts->call(bind,nullptr,nullptr,&result,2,handlers[base],item.value.form)&&result.type==1&&result.value.number==1)++bound;
    }
    diagnostic("bound drinks="+std::to_string(bound));
}
XrResult XRAPI_CALL create(XrActionSet set,const XrActionCreateInfo* info,XrAction* out){
    auto r=createAction(set,info,out);
    if(XR_SUCCEEDED(r)){
        Action a;a.grip=hasGrip&&!strcmp(info->actionName,"squeeze");a.stick=hasWalking&&!strcmp(info->actionName,"thumbstick");
        if(a.grip||a.stick){std::lock_guard<std::mutex> lock(inputLock);actions[*out]=a;}
    }
    return r;
}
XrResult XRAPI_CALL destroy(XrAction action){
    auto r=destroyAction(action);if(XR_SUCCEEDED(r)){std::lock_guard<std::mutex> lock(inputLock);actions.erase(action);}return r;
}
XrResult XRAPI_CALL sync(XrSession session,const XrActionsSyncInfo* info){
    auto r=syncActions(session,info);if(XR_SUCCEEDED(r)){std::lock_guard<std::mutex> lock(inputLock);++syncId;}return r;
}
void remember(Sample& s,float x,float y,bool active,XrTime nativeTime){
    s.changed=active&&s.active&&(s.x!=x||s.y!=y);
    if(s.changed)s.time=nativeTime;
    else if(!s.active)s.time=nativeTime;
    s.active=active;s.generation=syncId;s.x=x;s.y=y;
}
XrResult XRAPI_CALL grip(XrSession session,const XrActionStateGetInfo* info,XrActionStateFloat* out){
    auto r=readFloat(session,info,out);if(XR_FAILED(r)||(info->subactionPath!=left&&info->subactionPath!=right))return r;
    std::lock_guard<std::mutex> lock(inputLock);auto it=actions.find(info->action);
    if(it==actions.end()||!it->second.grip)return r;
    auto& s=it->second.hands[info->subactionPath==right];
    if(!gameplay||!config.grip){s={};return r;}
    if(s.generation!=syncId){float raw=out->currentState;float v=s.grip.value(raw,out->isActive!=0,config);
        remember(s,v,0,out->isActive!=0,out->lastChangeTime);
        if(s.changed&&!qaDir.empty())diagnostic("grip "+std::to_string(raw)+" -> "+std::to_string(v));}
    out->currentState=s.x;out->lastChangeTime=s.time;out->changedSinceLastSync=s.changed;return r;
}
XrResult XRAPI_CALL stick(XrSession session,const XrActionStateGetInfo* info,XrActionStateVector2f* out){
    auto r=readVector(session,info,out);if(XR_FAILED(r)||info->subactionPath!=left)return r;
    std::lock_guard<std::mutex> lock(inputLock);auto it=actions.find(info->action);
    if(it==actions.end()||!it->second.stick)return r;
    auto& s=it->second.hands[0];if(!gameplay||!config.walking){s={};return r;}
    if(s.generation!=syncId){const auto raw=out->currentState;float x=raw.x,y=raw.y;
        s.walk.apply(x,y,out->isActive!=0,config);remember(s,x,y,out->isActive!=0,out->lastChangeTime);
        if(s.changed&&!qaDir.empty())diagnostic("walk "+std::to_string(raw.y)+" -> "+std::to_string(y));}
    out->currentState={s.x,s.y};out->lastChangeTime=s.time;out->changedSinceLastSync=s.changed;return r;
}
XrResult XRAPI_CALL proc(XrInstance instance,const char* name,PFN_xrVoidFunction* out){
    if(!name||!out)return XR_ERROR_VALIDATION_FAILURE;
    if(!strcmp(name,"xrGetInstanceProcAddr")){*out=(PFN_xrVoidFunction)proc;return XR_SUCCESS;}
    auto r=nextProc(instance,name,out);if(XR_FAILED(r))return r;
#define ROUTE(key,original,handler) if(!strcmp(name,key)){original=reinterpret_cast<decltype(original)>(*out);*out=(PFN_xrVoidFunction)handler;}
    if(hasGrip||hasWalking){
        ROUTE("xrCreateAction",createAction,create)
        ROUTE("xrDestroyAction",destroyAction,destroy)
        ROUTE("xrSyncActions",syncActions,sync)
        if(hasGrip){ROUTE("xrGetActionStateFloat",readFloat,grip)}
        if(hasWalking){ROUTE("xrGetActionStateVector2f",readVector,stick)}
    }
    if(adjustHeight){
        using namespace height_layer;
        ROUTE("xrWaitFrame",waitFrame,onWaitFrame)
        ROUTE("xrCreateReferenceSpace",height_layer::create,onCreate)
        ROUTE("xrDestroySpace",height_layer::destroy,onDestroy)
        ROUTE("xrLocateSpace",locateSpace,onLocateSpace)
        ROUTE("xrLocateViews",locateViews,onLocateViews)
        ROUTE("xrLocateHandJointsEXT",locateHand,onLocateHand)
        ROUTE("xrLocateBodyJointsFB",locateBody,onLocateBody)
        ROUTE("xrEndFrame",forwardEnd,onEndFrame)
        ROUTE("xrDestroySession",forwardDestroySession,onDestroySession)
    }
#undef ROUTE
    return r;
}
XrResult XRAPI_CALL instance(const XrInstanceCreateInfo* info,const XrApiLayerCreateInfo* layers,XrInstance* out){
    if(!activeBuild||!layers||!layers->nextInfo)return XR_ERROR_INITIALIZATION_FAILED;
    auto* next=layers->nextInfo;nextProc=next->nextGetInstanceProcAddr;
    auto chain=*layers;chain.nextInfo=next->next;
    auto r=next->nextCreateApiLayerInstance(info,&chain,out);if(XR_FAILED(r))return r;
    nextProc(*out,"xrStringToPath",reinterpret_cast<PFN_xrVoidFunction*>(&stringToPath));
    if(stringToPath){stringToPath(*out,"/user/hand/left",&left);stringToPath(*out,"/user/hand/right",&right);}
    if(adjustHeight){height_layer::heightProvider=groundHeight;height_layer::init(nextProc,*out);
        height_layer::forwardEnd=height_layer::realEnd;height_layer::forwardDestroySession=height_layer::realDestroySession;}
    diagnostic("XR ready height="+std::to_string(height.load())+" grip="+std::to_string(config.grip)+" walking="+std::to_string(config.walking));return r;
}
void __cdecl message(Message* m){
    if(m->type==DeferredInit){if(hasGrip||hasWalking)menu=scripts->expression("MenuMode");if(bottles)bindDrinks();}
    if(m->type==PostLoadGame||m->type==NewGame)loaded=m->type==NewGame||m->data;
    if(m->type==PreLoadGame||m->type==ExitMenu||exitToDesktop(m->type)){loaded=false;gameplay=false;}
    if(m->type==MainLoop&&loaded&&menu){
        Element value;bool playing=scripts->call(menu,nullptr,nullptr,&value,0)&&value.type==1&&value.value.number==0;
        if(gameplay.exchange(playing)!=playing){
            std::lock_guard<std::mutex> lock(inputLock);
            for(auto& entry:actions)for(auto& sample:entry.second.hands)sample={};
            diagnostic(playing?"gameplay":"menu");
        }
    }
    if(m->type==MainLoop&&loaded&&!qaDir.empty()){
        static ULONGLONG next=0;auto now=GetTickCount64();if(now<next)return;next=now+250;
        std::error_code error;if(!std::filesystem::remove(qaDir/"field-probe",error))return;
        auto number=[](const char* expr){auto fn=scripts->expression(expr);Element e;if(!fn||!scripts->call(fn,nullptr,nullptr,&e,0))return -1.;
            return e.type==1?e.value.number:e.type==2&&e.value.form?double(e.value.form->id):-1.;};
        std::ofstream out(qaDir/"field-state.tmp");out<<std::setprecision(14)<<number("player.GetItemCount NukaColaBottle")<<" "<<number("player.GetItemCount DrinkingGlass02")<<" "<<number("GetFormFromMod \"Filthy Saloon Supplies.esp\" \"803\"")<<" "<<number("GetRecipeMenuCategory")<<" "<<number("GetRecipeMenuSelection")<<" "<<number("MenuMode")<<" "<<number("player.GetItemCount NukaCola");out.close();
        MoveFileExW((qaDir/"field-state.tmp").c_str(),(qaDir/"field-state.txt").c_str(),MOVEFILE_REPLACE_EXISTING);
    }
}
}
extern "C" bool __cdecl NVSEPlugin_Query(const NVSE* nvse,PluginInfo* info){
    *info={1,"FilthyFieldComfort",1};return !nvse->isEditor&&nvse->runtime==0x040020D0&&nvse->version>=6;
}
static bool setUp(const NVSE* nvse){
    if(!build_adapter::headsetLoaded())return true;
    if(!build_adapter::fieldBuild(build_adapter::identifyTTWVR(GetModuleHandleW(L"TTWVR.dll"))))return false;
    // MO2's virtual Data path composes independently selected option files.
    const auto installed=std::filesystem::path(nvse->runtimeDirectory())/"Data/NVSE/Plugins/FilthyField";
    const auto local=fc_profile::file("FilthyField\\Height.ini");
    const auto folder=local.empty()?installed:std::filesystem::path(local).parent_path();
    fieldFolder=folder;
    auto read=[&](const wchar_t* file,const wchar_t* key,const wchar_t* fallback){
        wchar_t buf[64];GetPrivateProfileStringW(L"Comfort",key,fallback,buf,64,(folder/file).c_str());return float(_wtof(buf));};
    auto readBool=[&](const wchar_t* file,const wchar_t* key,int fallback){
        return GetPrivateProfileIntW(L"Comfort",key,fallback,(folder/file).c_str())!=0;};
    adjustHeight=std::filesystem::exists(folder/"Height.ini");
    if(adjustHeight){
        float h=read(L"Height.ini",L"HeightOffsetCm",L"20")*.01f;
        height=std::isfinite(h)?std::clamp(h,-.5f,1.2f):0.f;
        heightEnabled=readBool(L"Height.ini",L"Enabled",1);
    }
    hasGrip=std::filesystem::exists(folder/"Grip.ini");
    hasWalking=std::filesystem::exists(folder/"Walking.ini");
    config.grip=hasGrip&&readBool(L"Grip.ini",L"Enabled",1);
    config.walking=hasWalking&&readBool(L"Walking.ini",L"Enabled",1);
    config.press=read(L"Grip.ini",L"Press",L".55");config.release=read(L"Grip.ini",L"Release",L".25");
    config.deadzone=read(L"Walking.ini",L"Deadzone",L".15");config.walkSpeed=read(L"Walking.ini",L"WalkSpeed",L".55");config.runStart=read(L"Walking.ini",L"RunStart",L".60");config.gameplay=1;fc_comfort::sanitize(config);
    wchar_t qa[MAX_PATH];auto len=GetEnvironmentVariableW(L"SEATED_TEST_DIR",qa,MAX_PATH);if(len&&len<MAX_PATH)qaDir=qa;
    bottles=std::filesystem::exists(installed/"Bottles.ini");
    scripts=static_cast<Scripts*>(nvse->queryInterface(6));arrays=static_cast<Arrays*>(nvse->queryInterface(5));auto messages=static_cast<Messaging*>(nvse->queryInterface(2));
    if(!scripts||!arrays||!messages||!messages->listen(nvse->getPluginHandle(),"NVSE",message))return false;
    if(!adjustHeight&&!hasGrip&&!hasWalking)return true;
    activeBuild=layer_discovery::append(L"XR_API_LAYER_PATH",installed.wstring())&&layer_discovery::append(L"XR_ENABLE_API_LAYERS",L"XR_APILAYER_FILTHY_field_comfort");
    return activeBuild;
}
extern "C" bool __cdecl NVSEPlugin_Load(const NVSE* nvse){setUp(nvse);return true;} // never refuse: see build_adapter.hpp
extern "C" bool __cdecl FC_FieldComfortRead(fc_field_comfort::State* out,uint32_t size){
    if(!out||size!=sizeof(*out))return false;
    std::lock_guard<std::mutex> lock(inputLock);
    *out={};
    out->hasHeight=adjustHeight?1:0;
    out->hasGrip=hasGrip?1:0;
    out->hasWalking=hasWalking?1:0;
    out->hasBottles=bottles?1:0;
    out->heightEnabled=heightEnabled.load()?1:0;
    out->gripEnabled=config.grip?1:0;
    out->walkingEnabled=config.walking?1:0;
    out->heightCm=height.load()*100.f;
    out->gripPress=config.press;
    out->gripRelease=config.release;
    out->walkDeadzone=config.deadzone;
    out->walkRunStart=config.runStart;
    out->walkSpeed=config.walkSpeed;
    return true;
}
extern "C" bool __cdecl FC_FieldComfortWrite(const fc_field_comfort::State* in,uint32_t size){
    if(!in||size!=sizeof(*in))return false;
    bool saved=true;
    auto writeFloat=[&](const std::filesystem::path& file,const wchar_t* key,float val,int digits){
        wchar_t buf[32];swprintf_s(buf,L"%.*f",digits,val);
        if(!WritePrivateProfileStringW(L"Comfort",key,buf,file.c_str()))saved=false;
    };
    auto writeInt=[&](const std::filesystem::path& file,const wchar_t* key,int val){
        wchar_t buf[16];swprintf_s(buf,L"%d",val);
        if(!WritePrivateProfileStringW(L"Comfort",key,buf,file.c_str()))saved=false;
    };
    std::lock_guard<std::mutex> lock(inputLock);
    if(adjustHeight){
        const float cm=std::isfinite(in->heightCm)?std::clamp(in->heightCm,-50.f,120.f):0.f;
        height=cm*.01f;
        heightEnabled=in->heightEnabled!=0;
        const auto file=fieldFolder/L"Height.ini";
        writeInt(file,L"Enabled",heightEnabled.load()?1:0);
        writeFloat(file,L"HeightOffsetCm",cm,1);
    }
    if(hasGrip){
        config.grip=in->gripEnabled!=0;
        if(std::isfinite(in->gripPress))config.press=in->gripPress;
        if(std::isfinite(in->gripRelease))config.release=in->gripRelease;
    }
    if(hasWalking){
        config.walking=in->walkingEnabled!=0;
        if(std::isfinite(in->walkDeadzone))config.deadzone=in->walkDeadzone;
        if(std::isfinite(in->walkRunStart))config.runStart=in->walkRunStart;
        if(std::isfinite(in->walkSpeed))config.walkSpeed=in->walkSpeed;
    }
    fc_comfort::sanitize(config);
    if(hasGrip){
        const auto file=fieldFolder/L"Grip.ini";
        writeInt(file,L"Enabled",config.grip?1:0);
        writeFloat(file,L"Press",config.press,2);
        writeFloat(file,L"Release",config.release,2);
    }
    if(hasWalking){
        const auto file=fieldFolder/L"Walking.ini";
        writeInt(file,L"Enabled",config.walking?1:0);
        writeFloat(file,L"Deadzone",config.deadzone,2);
        writeFloat(file,L"RunStart",config.runStart,2);
        writeFloat(file,L"WalkSpeed",config.walkSpeed,2);
    }
    return saved;
}
extern "C" XrResult XRAPI_CALL xrNegotiateLoaderApiLayerInterface(const XrNegotiateLoaderInfo* info,const char* name,XrNegotiateApiLayerRequest* req){
    if(!info||!name||strcmp(name,layerName)||!req||info->minInterfaceVersion>1||info->maxInterfaceVersion<1)return XR_ERROR_INITIALIZATION_FAILED;
    req->layerInterfaceVersion=1;req->layerApiVersion=XR_MAKE_VERSION(1,0,0);req->getInstanceProcAddr=proc;req->createApiLayerInstance=instance;return XR_SUCCESS;
}
