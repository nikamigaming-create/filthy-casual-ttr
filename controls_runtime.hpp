#pragma once
#include "controls_model.hpp"
#include "controls_catalog.hpp"
#include "controls_ini.hpp"
#include "json_string.hpp"
#include "settings_ui.hpp"
#include <mutex>
#include <fstream>
#include <filesystem>
namespace controls_runtime {
inline bool remappingEnabled(){auto m=GetModuleHandleW(L"SeatedControls.dll");auto f=m?reinterpret_cast<bool(__cdecl*)(const char*)>(GetProcAddress(m,"FC_FeatureEnabled")):nullptr;return !f||f("ControllerRemapping");}
inline bool editorInstalled(){
 auto core=GetModuleHandleW(L"SeatedControls.dll");
 using Check=bool(__cdecl*)();
 auto check=core?reinterpret_cast<Check>(GetProcAddress(core,"FC_FieldEditorAvailable")):nullptr;
 return !check||check();
}
using namespace fc_controls;
inline std::mutex mutex;
inline Engine engine,accessEngine;
inline controls_ini::Config iniBindings;inline std::set<std::string> iniApplied;inline bool accessDown=false,startupEditorPending=false;
inline std::string iniStatus;
inline std::array<std::string,2> devicePaths{},deviceTitles{},deviceAssets{};
inline Profiles profiles;inline std::string bank="onfoot",liveMode="onfoot";inline bool followMode=true;
inline Frame physical{},previous{},gameplay{};

inline int pointerRow=-1,pointerHand=1;inline float pointerX=0,pointerY=0;inline uint64_t pointerAt=0;
inline bool available=false,captureTouches=false;
inline bool visible=false,draining=false,initialized=false,dirty=false,openRequested=false,wristEditor=false;
inline int wristChoice=-1;
inline bool wristBack=false;
inline unsigned epoch=0;
inline int selected=0,slot=1,phase=0; // browse, release, capture, confirm
inline Binding proposal;
inline bool captured=false;
inline uint64_t recoveryAt=0,navigationAt=0,captureAt=0;
inline bool recoveryFired=false,recoveryArmed=false;
inline std::string status="Native defaults. Select a control to change its binding.",directory;
inline std::array<std::string,9> originals;
inline std::array<bool,9> observed{};
inline bool addonPrevious[actionCount-nativeCount]{};
constexpr int rows=actionCount+4;
inline void pluginState(){
 auto m=GetModuleHandleW(L"SeatedControls.dll");if(!m)return;
 using State=void(__cdecl*)(unsigned,unsigned);auto f=reinterpret_cast<State>(GetProcAddress(m,"SC_ControlsState"));
 unsigned overrides=0;if(remappingEnabled())for(int i=0;i<actionCount-nativeCount;i++)if(engine.profile.bindings[nativeCount+i].source!=-1)overrides|=1u<<i;
 if(f)f(visible||draining?1:0,overrides);
}
inline std::string path(int n){return directory+"\\profile-"+std::to_string(n)+".fcp";}
inline std::string read(const std::string&p){std::ifstream in(p,std::ios::binary);return {std::istreambuf_iterator<char>(in),{}};}
inline bool atomicWrite(const std::string&p,const std::string&data){
 auto tmp=p+".tmp-"+std::to_string(GetCurrentProcessId());auto h=CreateFileA(tmp.c_str(),GENERIC_WRITE,0,nullptr,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);if(h==INVALID_HANDLE_VALUE)return false;
 DWORD written=0;bool ok=WriteFile(h,data.data(),DWORD(data.size()),&written,nullptr)&&written==data.size()&&FlushFileBuffers(h);CloseHandle(h);
 if(ok){if(GetFileAttributesA(p.c_str())!=INVALID_FILE_ATTRIBUTES){auto backup=p+".bak";ok=ReplaceFileA(p.c_str(),tmp.c_str(),backup.c_str(),REPLACEFILE_IGNORE_MERGE_ERRORS,nullptr,nullptr)!=0;}else ok=MoveFileExA(tmp.c_str(),p.c_str(),MOVEFILE_WRITE_THROUGH)!=0;}
 if(!ok)DeleteFileA(tmp.c_str());return ok;
}

inline bool storeBank(){if(!profiles.modes.count(bank)&&profiles.modes.size()>=32){status="Profile contains 32 modes. Load a new slot before adding another.";return false;}profiles.get(bank)=engine.profile;return true;}
inline bool fits(const Profiles& p){size_t count=p.modes.size();for(auto& m:controls_catalog::modes)if(!p.modes.count(m.id))++count;return count<=32;}
inline Profile& configuredBank(const std::string&id){auto& p=profiles.get(id);if(iniApplied.insert(id).second)iniBindings.apply(id,p);return p;}
inline void readIniBindings(){
 char path[MAX_PATH]{};auto module=GetModuleHandleW(L"SeatedControls.dll");
 if(module&&GetModuleFileNameA(module,path,MAX_PATH)){auto dot=strrchr(path,'.');if(dot)strcpy_s(dot,5,".ini");}
 char test[MAX_PATH]{};if(GetEnvironmentVariableA("SEATED_TEST_DIR",test,MAX_PATH)){auto p=std::string(test)+"\\controls-test.ini";strncpy_s(path,p.c_str(),_TRUNCATE);}
 controls_ini::Config candidate;if(!controls_ini::decode(read(path),candidate)){iniStatus="INI bindings rejected; saved controls retained. Check spelling and values.";return;}
 iniBindings=candidate;startupEditorPending=iniBindings.openOnStart;accessEngine.profile.bindings[0]=iniBindings.editor;accessEngine.reset();iniApplied.clear();
 if(!candidate.global.empty()||!candidate.modes.empty())iniStatus="INI overrides applied. INI takes precedence on launch and Load.";
}
inline void changeBank(const std::string& id){if(bank==id)return;storeBank();bank=id;selected=0;engine.profile=profiles.modes.count(bank)||profiles.modes.size()<32?configuredBank(bank):Profile{};engine.reset();draining=true;for(auto& v:addonPrevious)v=false;phase=0;captureAt=0;captured=false;pluginState();}
inline std::vector<int> displayed(const std::string& id){std::vector<int> out;auto& m=controls_catalog::find(id);for(int i=0;i<actionCount;i++)if(m.labels[i]!="Unused channel")out.push_back(i);for(int i=actionCount;i<rows;i++)out.push_back(i);return out;}
inline void browseMode(int direction){
 const auto& modes=controls_catalog::modes;
 if(modes.empty())return;
 followMode=false;
 auto current=std::find_if(modes.begin(),modes.end(),[](const auto& mode){return mode.id==bank;});
 const size_t index=current==modes.end()?0:size_t(current-modes.begin());
 changeBank(modes[(index+(direction>0?1:modes.size()-1))%modes.size()].id);
 status="Editing "+controls_catalog::find(bank).title;
}
inline int position(const std::vector<int>& list,int row){auto p=std::find(list.begin(),list.end(),row);return p==list.end()?0:int(p-list.begin());}
using fc_json::jsonString;
inline std::string catalogJson(){std::ostringstream o;o<<"{\"version\":1,\"sources\":[";for(int i=0;i<sourceCount;i++){if(i)o<<',';o<<jsonString(sourceNames[i]);}o<<"],\"modes\":[";bool first=true;for(auto& m:controls_catalog::modes){if(!first)o<<',';first=false;o<<"{\"id\":"<<jsonString(m.id)<<",\"title\":"<<jsonString(m.title)<<",\"available\":"<<(m.available?"true":"false")<<",\"actions\":[";for(int i=0;i<actionCount;i++){if(i)o<<',';o<<jsonString(m.labels[i]);}o<<"]}";}o<<"]}";return o.str();}
inline void pollMode(uint64_t now){auto before=controls_catalog::scanned;controls_catalog::discover(now);if(before!=controls_catalog::scanned){for(auto& m:controls_catalog::modes)if(profiles.modes.count(m.id)||profiles.modes.size()<32)configuredBank(m.id);static std::string written;auto json=catalogJson();if(json!=written&&atomicWrite(directory+"\\catalog.json",json))written=json;}
 liveMode=controls_catalog::current();if(!visible||followMode)changeBank(liveMode);}
inline void init(){if(initialized)return;initialized=true;controls_catalog::discover(GetTickCount64());char root[MAX_PATH]{};
 DWORD length=GetEnvironmentVariableA("SEATED_TEST_DIR",root,MAX_PATH);
 if(!length)length=GetEnvironmentVariableA("FC_PROFILE_DIR",root,MAX_PATH);
 if(length&&length<MAX_PATH)directory=std::string(root)+"\\controls-profiles";
 else{GetEnvironmentVariableA("LOCALAPPDATA",root,MAX_PATH);directory=std::string(root)+"\\FilthyCasualTTR\\Controls";}
 std::error_code error;std::filesystem::create_directories(directory,error);
 auto active=read(directory+"\\active.txt");if(active.size()==1&&active[0]>='1'&&active[0]<='8')slot=active[0]-'0';
 auto data=read(path(slot));originals[slot]=data;observed[slot]=true;Profiles p;if(!data.empty()){if(decode(data,p)&&fits(p)){profiles=p;engine.profile=profiles.get(bank);}else status="Profile rejected; using native defaults. Saved file was not changed.";}
 readIniBindings();engine.profile=configuredBank(bank);if(!iniStatus.empty())status=iniStatus;pluginState();
}
inline void open(){followMode=true;changeBank(liveMode);visible=true;draining=true;phase=1;captured=false;openRequested=false;engine.reset();++epoch;status="Release buttons, then choose a binding. Changes stay temporary until saved. "+iniStatus;pluginState();}
inline void close(){changeBank(liveMode);visible=false;wristEditor=false;wristChoice=-1;wristBack=false;draining=true;phase=0;engine.reset();status=dirty?"Unsaved changes remain active this session.":"Profile active.";pluginState();}
inline bool neutral(const Frame&f){for(int i=0;i<sourceCount;i++)if(!controller_profiles::touch(i)&&f[i].active&&std::abs(f[i].value)>.15f)return false;return true;}
inline void load(){auto data=read(path(slot));Profiles p;if(data.empty()||!decode(data,p)||!fits(p)){status="No valid saved profile in this slot. Current controls kept.";return;}
 profiles=p;iniApplied.clear();engine.profile=configuredBank(bank);engine.reset();originals[slot]=data;observed[slot]=true;dirty=false;draining=true;status="Profile "+std::to_string(slot)+" loaded. Release controls to apply. "+iniStatus;atomicWrite(directory+"\\active.txt",std::to_string(slot));pluginState();}
inline void save(){auto existing=read(path(slot));if(!observed[slot]){originals[slot]=existing;if(!existing.empty()){status="This slot contains a profile. Load it first before overwriting.";return;}observed[slot]=true;}
 if(existing!=originals[slot]){status="Profile changed on disk; load it before saving. Nothing overwritten.";return;}
 if(!storeBank())return;auto data=encode(profiles);Profiles checked;if(!decode(data,checked)){status="Profile validation failed; saved file kept.";return;}if(!atomicWrite(path(slot),data)){status="Save failed. Current bindings kept; check profile folder permissions.";return;}
 originals[slot]=data;dirty=false;status="Saved profile "+std::to_string(slot)+" for next launch.";if(!atomicWrite(directory+"\\active.txt",std::to_string(slot)))status="Profile saved; could not select it for next launch.";
}
inline int conflicts(const Binding&b,int row){int n=0;if(b.source<0)return n;for(int i=0;i<actionCount;i++)if(i!=row){auto other=engine.profile.bindings[i];if(other.source==b.source&&other.modifier==b.modifier)++n;}return n;}
inline void invalidate(){std::lock_guard<std::mutex> lock(mutex);available=false;visible=false;wristEditor=false;wristChoice=-1;wristBack=false;draining=false;openRequested=false;gameplay={};phase=0;captureAt=0;recoveryAt=0;recoveryArmed=false;engine.reset();accessEngine.reset();accessDown=false;physical={};previous={};for(auto& v:addonPrevious)v=false;status="Input session interrupted; release controls before using a profile.";pluginState();}
inline void update(const Frame&f,uint64_t now){std::lock_guard<std::mutex> lock(mutex);init();pollMode(now);physical=f;
 if(auto module=GetModuleHandleW(L"SeatedControls.dll")){using Raw=unsigned(__cdecl*)(const char*,int,int,float,float);auto fn=reinterpret_cast<Raw>(GetProcAddress(module,"SC_Input"));if(fn)for(int h=0;h<2;h++)fn("fc_physical",h,f[h*5].active?8:0,f[h*5+1].value,f[h*5].value);}
 bool pointing=pointerAt&&now-pointerAt<180&&pointerRow>=0;
 auto down=[&](int i){return f[i].active&&f[i].value>.55f;};auto press=[&](int i){return down(i)&&(!previous[i].active||previous[i].value<=.55f);};
 bool focused=f[0].active||f[5].active;if(!available&&focused){available=true;draining=true;engine.reset();pluginState();}bool recovery=down(10)&&down(9);
 if(!recovery){recoveryAt=0;recoveryFired=false;recoveryArmed=true;}
 if(recovery&&recoveryArmed&&!recoveryFired&&editorInstalled()){if(!recoveryAt)recoveryAt=now;if(now-recoveryAt>=1000){recoveryFired=true;if(visible)close();else open();}}
 gameplay=f;
 accessEngine.update(gameplay,now,!focused);bool access=accessEngine.output[0].active&&accessEngine.output[0].value>.55f;
 if(access&&!accessDown&&editorInstalled()){if(visible)close();else open();}accessDown=access;
 if(startupEditorPending&&focused){startupEditorPending=false;if(editorInstalled())open();}
 if(openRequested&&focused)open();
 if(!focused){engine.reset();draining=true;recoveryAt=0;recoveryArmed=false;if(visible){phase=1;captured=false;status="Tracking paused. Release controls when focus returns.";}}
 if(draining&&focused&&neutral(f)&&!recovery){draining=false;if(visible&&phase==1)phase=0;pluginState();}
 if(visible&&!draining&&focused){
  const int choice=wristChoice;const bool back=wristBack;
  wristChoice=-1;wristBack=false;
  if(wristEditor&&phase==0&&choice>=0)selected=choice;
  bool pointedClick=pointing&&press(pointerHand?5:0);
  if(phase==0){
   if(pointedClick&&(pointerRow==rows+5||pointerRow==rows+6||pointerRow==rows+7)){
    if(pointerRow==rows+7){followMode=true;changeBank(liveMode);}else{followMode=false;size_t n=0;for(size_t i=0;i<controls_catalog::modes.size();i++)if(controls_catalog::modes[i].id==bank)n=i;auto count=controls_catalog::modes.size();n=(n+(pointerRow==rows+6?1:count-1))%count;changeBank(controls_catalog::modes[n].id);}status="Editing "+controls_catalog::find(bank).title+". Saved independently; gameplay follows the active mode.";
   }
   if(pointedClick&&pointerRow<rows)selected=pointerRow;
   if(pointedClick&&pointerRow==rows){auto list=displayed(bank);selected=list[std::max(0,(position(list,selected)/6-1)*6)];}
   if(pointedClick&&pointerRow==rows+1){auto list=displayed(bank);selected=list[std::min(int(list.size())-1,(position(list,selected)/6+1)*6)];}
   if(wristEditor&&press(9))browseMode(1);
   if(press(8)||back){close();}
   else{
    int step=down(18)?-1:down(17)?1:0;
    if(step&&(now-navigationAt>260||press(18)||press(17))){auto list=displayed(bank);selected=list[(position(list,selected)+step+int(list.size()))%int(list.size())];navigationAt=now;}
    if(press(11)||press(12)){slot=(slot+(press(12)?1:7)-1)%8+1;status="Profile slot "+std::to_string(slot)+". Use Save or Load below.";}
    if(selected<actionCount&&(profiles.modes.count(bank)||profiles.modes.size()<32)){
     if(press(4)){captureTouches=!captureTouches;status=captureTouches?"Capture includes capacitive touch sensors.":"Capture buttons, sticks and separate thumb rests.";}
     if(press(15)||press(16)){auto& b=engine.profile.bindings[selected];b.delay=std::clamp(b.delay+(press(16)?100:-100),200,2000);dirty=true;engine.reset();status="Gesture threshold: "+std::to_string(b.delay)+"ms";}
     if(press(2)){auto& b=engine.profile.bindings[selected];if(b.source>=0){b.gesture=Gesture((b.gesture+1)%5);dirty=true;engine.reset();status=bindingText(b);}else status="Assign a button before choosing Tap / Hold.";}
     if(press(3)){engine.profile.bindings[selected]=defaults(selected);dirty=true;engine.reset();status="Selected binding restored to default.";pluginState();}
     if(pointedClick&&pointerRow==rows+4){engine.profile.bindings[selected]={-2,-1,Level,600};dirty=true;engine.reset();status="Selected binding disabled. Y restores it.";pluginState();}
    }
    if(press(7)||choice>=0||(pointedClick&&pointerRow<rows)){
     if(selected<actionCount&& !profiles.modes.count(bank)&&profiles.modes.size()>=32){status="No room for another mode. Load a smaller profile before editing.";}
     else if(selected<actionCount){proposal=engine.profile.bindings[selected];proposal.source=-2;proposal.modifier=-1;captured=false;phase=1;draining=true;captureAt=now;status="Release buttons, then press the new input or two-input combo.";}
     else if(selected==actionCount)save();else if(selected==actionCount+1)load();
     else if(selected==actionCount+2){engine.profile=Profile{};engine.reset();dirty=true;status="All bindings restored to TTR / Filthy Casuals defaults.";pluginState();}
     else close();
    }
   }
  }else if(phase==2&&back){phase=0;captured=false;captureAt=0;status="Capture cancelled; no change.";
  }else if(phase==2){
   for(int i=0;i<sourceCount;i++)if(press(i)){
    // A button contact sensor is not a second input for its own click.
    if(controller_profiles::touch(i)&&i!=19&&i!=20&&!captureTouches)continue;
    if(captured){auto*cp=controller_profiles::find(devicePaths[controller_profiles::hands[i]]);if(cp&&proposal.source>=0&&*cp->paths[i]&&std::string(cp->paths[i])==cp->paths[proposal.source])continue;}
    if(!captured){proposal.source=i;captured=true;captureAt=now;}
    else if(i!=proposal.source&&proposal.modifier<0&&now-captureAt<350)proposal.modifier=i;
   }
   if(captured&&!down(proposal.source)&&(proposal.modifier<0||!down(proposal.modifier))){phase=3;status="Proposed: "+bindingText(proposal);int n=conflicts(proposal,selected);if(n)status+=" | Shared by "+std::to_string(n)+" other binding(s). A keeps both.";}
   if(now-captureAt>15000){phase=0;status="Capture cancelled; no change.";}
  }else if(phase==3){
   if(press(8)||back||(pointedClick&&pointerRow==rows+3)){phase=0;status="Change cancelled.";}
   else if(press(7)||choice==selected||(pointedClick&&pointerRow==rows+2)){engine.profile.bindings[selected]=proposal;dirty=true;engine.reset();phase=0;status="Binding applied. Save profile to keep it for next launch.";pluginState();}
   else if(press(2)){proposal.gesture=Gesture((proposal.gesture+1)%5);status="Proposed: "+bindingText(proposal);}
  }
 }
 // Phase 1 uses a release barrier; then capture starts only for an edited row.
 if(visible&&!draining&&phase==0&&proposal.source==-2&&captureAt&&now>=captureAt){phase=2;captureAt=now;proposal.source=-3;}
 if(phase!=1&&phase!=2)captureAt=0;
 engine.update(gameplay,now,visible||draining||!focused||!remappingEnabled());
 for(int i=0;i<actionCount-nativeCount;i++){auto v=engine.output[nativeCount+i];bool on=v.active&&v.value>.55f;if(on&&!addonPrevious[i]&&!visible&&!draining){auto m=GetModuleHandleW(L"SeatedControls.dll");using Fn=void(__cdecl*)(int);auto fn=m?reinterpret_cast<Fn>(GetProcAddress(m,"SC_ControlAction")):nullptr;if(fn)fn(i);}addonPrevious[i]=on;}
 previous=f;
}
inline bool route(int destination,Sample&sample){std::lock_guard<std::mutex> lock(mutex);if(destination<0||destination>=nativeCount)return false;
 if(!remappingEnabled()&&!visible&&!draining)return false;
 if(!available){if(engine.profile.bindings[destination]==defaults(destination)||engine.profile.bindings[destination].source==-1)return false;sample={};return true;}
 if(visible||draining){sample.value=0;return true;}
 if(recoveryAt&&(destination==9||destination==10)){sample.value=0;return true;}
 if(engine.profile.bindings[destination]==defaults(destination)||engine.profile.bindings[destination].source==-1)return false;
 if(engine.profile.bindings[destination].source<0){sample.value=0;return true;}
 sample=engine.output[destination];return true;
}
struct View {bool visible=false;unsigned epoch=0;int selected=0,slot=1,phase=0;bool dirty=false;Profile profile;Binding proposal;Frame physical;std::string status;std::string mode,title,description,live;bool automatic;std::array<std::string,actionCount> labels;std::vector<int> displayedRows;std::array<std::string,2> devicePaths,deviceTitles,deviceAssets;std::array<std::string,sourceCount> sourceLabels;};
inline void pointer(int row,int hand,float x,float y){std::lock_guard<std::mutex> lock(mutex);pointerRow=row;pointerHand=hand;pointerX=x;pointerY=y;pointerAt=row>=0?GetTickCount64():0;}
inline View snapshot(){std::lock_guard<std::mutex> lock(mutex);if(controls_catalog::modes.empty())controls_catalog::modes.push_back(controls_catalog::native());return {visible,epoch,selected,slot,phase,dirty,engine.profile,proposal,physical,status,bank,controls_catalog::find(bank).title,controls_catalog::find(bank).description,liveMode,followMode,controls_catalog::find(bank).labels,displayed(bank),devicePaths,deviceTitles,deviceAssets,fc_controls::sourceLabels};}
inline void request(){std::lock_guard<std::mutex> lock(mutex);openRequested=editorInstalled();}
inline bool ownWrist(){std::lock_guard<std::mutex> lock(mutex);return wristEditor;}
inline bool wrist(unsigned command,int clickedRow,fc_settings::View& out){
 std::lock_guard<std::mutex> lock(mutex);
 if(command==fc_settings::EditorClose){if(wristEditor)close();return true;}
 if(command==fc_settings::EditorOpen){
  if(!editorInstalled())return false;
  init();open();wristEditor=true;pointerRow=-1;pointerAt=0;proposal={};captureAt=0;
 }
 if(!visible||!wristEditor)return false;
 out={};out.epoch=epoch;out.page=fc_settings::WristControls;
 const auto& mode=controls_catalog::find(bank);
 sprintf_s(out.title,"CONTROLS / SLOT %d",slot);
 const auto current=displayed(bank);
 const int selectedAt=position(current,selected);
 const int first=std::clamp(selectedAt-2,0,std::max(0,int(current.size())-fc_settings::DeviceRows));
 if(command==fc_settings::EditorBack)wristBack=true;
 if(command==fc_settings::EditorChoose&&clickedRow>=0&&clickedRow<fc_settings::DeviceRows&&first+clickedRow<int(current.size()))wristChoice=current[first+clickedRow];
 constexpr const char* actions[]{"Save profile","Load profile","Reset mode","Back"};
 for(int i=first;i<std::min(first+fc_settings::DeviceRows,int(current.size()));++i){
  const auto id=current[i];
  auto& row=out.rows[out.count++];
  if(id<actionCount){
   strncpy_s(row.label,mode.labels[id].c_str(),_TRUNCATE);
   const auto& binding=engine.profile.bindings[id];
   const auto value=binding==defaults(id)?std::string("Default"):binding.source<0?std::string("Unbound"):
       std::string(sourceNames[binding.source]);
   strncpy_s(row.value,value.c_str(),_TRUNCATE);
  }else strncpy_s(row.label,actions[id-actionCount],_TRUNCATE);
 }
 out.selected=selectedAt-first;
 strncpy_s(out.note,(phase==0?mode.title+" | "+status:status).c_str(),_TRUNCATE);
 return true;
}
inline std::string diagnostics(){std::lock_guard<std::mutex> lock(mutex);std::ostringstream out;out<<"{\"mode\":\""<<bank<<"\",\"liveMode\":\""<<liveMode<<"\",\"modeCount\":"<<controls_catalog::modes.size()<<",\"visible\":"<<(visible?"true":"false")<<",\"draining\":"<<(draining?"true":"false")<<",\"phase\":"<<phase<<",\"selected\":"<<selected<<",\"pointerRow\":"<<pointerRow<<",\"slot\":"<<slot<<",\"bindings\":[";for(int i=0;i<actionCount;i++){if(i)out<<',';auto b=engine.profile.bindings[i];out<<'['<<b.source<<','<<b.modifier<<','<<b.gesture<<']';}out<<"],\"outputs\":[";for(int i=0;i<actionCount;i++){if(i)out<<',';out<<engine.output[i].value;}out<<"],\"physical\":[";for(int i=0;i<sourceCount;i++){if(i)out<<',';out<<physical[i].value;}out<<"],\"devices\":["<<jsonString(devicePaths[0])<<','<<jsonString(devicePaths[1])<<"]}";return out.str();}
}
