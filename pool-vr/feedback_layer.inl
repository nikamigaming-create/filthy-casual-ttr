// Reuse the game's existing two-hand output. Never create an action set,
// modify a binding, start a session, or call OpenXR from the game thread.
namespace feedback {
struct Output {
 XrAction action=XR_NULL_HANDLE;
 XrActionSet owner=XR_NULL_HANDLE;
 XrPath paths[2]{};
 ULONGLONG busy[2]{};
};
Output output;
PFN_xrDestroyActionSet destroySet=nullptr;
PFN_xrApplyHapticFeedback apply=nullptr;
void remember(XrActionSet set,const XrActionCreateInfo& i,XrAction a){
 if(i.actionType!=XR_ACTION_TYPE_VIBRATION_OUTPUT||i.countSubactionPaths!=2||!i.subactionPaths)return;
 int first=hand(i.subactionPaths[0]),second=hand(i.subactionPaths[1]);
 if(first<0||second<0||first==second)return;
 std::lock_guard<std::mutex> guard(mutex);
 if(output.action)return;
 output.action=a;output.owner=set;
 output.paths[first]=i.subactionPaths[0];output.paths[second]=i.subactionPaths[1];
}
XrResult XRAPI_CALL eraseSet(XrActionSet set){
 auto r=destroySet(set);
 if(XR_SUCCEEDED(r)){
  std::lock_guard<std::mutex> guard(mutex);
  if(output.owner==set)output={};
 }
 return r;
}
XrResult XRAPI_CALL observe(XrSession session,const XrHapticActionInfo* info,const XrHapticBaseHeader* data){
 auto r=apply(session,info,data);
 if(r==XR_SUCCESS&&info&&data&&data->type==XR_TYPE_HAPTIC_VIBRATION){
  auto duration=reinterpret_cast<const XrHapticVibration*>(data)->duration;
  const auto now=GetTickCount64();
  const auto hold=duration>0?ULONGLONG(duration/1000000)+1:20ULL;
  std::lock_guard<std::mutex> guard(mutex);
  if(info->action==output.action)
   for(int h=0;h<2;++h)if(!info->subactionPath||info->subactionPath==output.paths[h])
    output.busy[h]=now+hold;
 }
 return r;
}
void post(XrSession session,bool focused){
 auto mod=GetModuleHandleW(L"FilthyCasualPool.dll");
 auto take=mod?reinterpret_cast<unsigned(__cdecl*)(unsigned,unsigned)>(GetProcAddress(mod,"FC_PoolFeedbackForHands")):nullptr;
 Output target;
 {std::lock_guard<std::mutex> guard(mutex);target=output;}
 const auto now=GetTickCount64();
 const unsigned busy=(now<target.busy[0]?1u:0u)|(now<target.busy[1]?2u:0u);
 const bool live=focused&&apply&&target.action;
 unsigned events=0;
 if(take)events=take(busy,live?1u:0u);
 else if(mod){
  auto old=reinterpret_cast<unsigned(__cdecl*)()>(GetProcAddress(mod,"FC_PoolFeedback"));
  if(old)events=old();
 }
 if(!events||!live)return;
 for(unsigned h=0;h<2;++h){
  const unsigned pulse=(events>>(h*16))&0xffffu;
  if(!pulse||GetTickCount64()<target.busy[h])continue;
  XrHapticActionInfo info{XR_TYPE_HAPTIC_ACTION_INFO};
  info.action=target.action;info.subactionPath=target.paths[h];
  XrHapticVibration v{XR_TYPE_HAPTIC_VIBRATION};
  v.frequency=XR_FREQUENCY_UNSPECIFIED;
  v.duration=XrDuration(pulse>>8)*1000000;
  v.amplitude=float(pulse&255)/255.f;
  // A runtime can reject an unbound output. Never retry a late pulse or
  // let a feedback failure change the application's input result.
  apply(session,&info,reinterpret_cast<const XrHapticBaseHeader*>(&v));
 }
}
}
