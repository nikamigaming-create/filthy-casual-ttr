// Called after sync, on the application's OpenXR thread. No engine objects
// leave the main thread. Reuse an existing per-hand action for short taps.
struct RangeBridge {
 std::atomic<XrAction> haptic{XR_NULL_HANDLE};
 PFN_xrApplyHapticFeedback apply=nullptr;
 void onAction(const XrActionCreateInfo& info,XrAction a){
  if(info.actionType==XR_ACTION_TYPE_VIBRATION_OUTPUT&&info.countSubactionPaths==2)haptic=a;
 }
 void post(XrSession session,int h,bool valid,const XrPosef& a){
  auto mod=GetModuleHandleW(L"SeatedControls.dll");
  if(!mod)return;
  using RepairPulse=unsigned(__cdecl*)(int);
  const auto repair=reinterpret_cast<RepairPulse>(GetProcAddress(mod,"SC_RepairPulse"));
  unsigned tap=repair?repair(h):0;
#ifdef FC_ARCHERY
  auto cb=mod?reinterpret_cast<fc_archery::Post>(GetProcAddress(mod,"SC_ArcheryPose")):nullptr;
  auto q=a.orientation;
  fc_archery::Axes v{{a.position.x,a.position.y,a.position.z},
    {-2*(q.x*q.z+q.w*q.y),2*(q.w*q.x-q.y*q.z),2*(q.x*q.x+q.y*q.y)-1},
    {2*(q.x*q.y-q.w*q.z),1-2*(q.x*q.x+q.z*q.z),2*(q.y*q.z+q.w*q.x)}};
  if(cb){
   const unsigned bow=cb(h,valid?&v:nullptr);
   if(!tap)tap=bow;
  }
#else
  (void)a;
#endif
  if(!tap||!valid||!haptic.load()||!gesture_input::hands[h])return;
  if(!apply&&nextGipa)nextGipa(currentInstance,"xrApplyHapticFeedback",reinterpret_cast<PFN_xrVoidFunction*>(&apply));
  if(!apply)return;
  XrHapticActionInfo info{XR_TYPE_HAPTIC_ACTION_INFO};
  info.action=haptic.load();info.subactionPath=gesture_input::hands[h];
  XrHapticVibration pulse{XR_TYPE_HAPTIC_VIBRATION};
  pulse.duration=XrDuration(tap>>8)*1000000;
  pulse.frequency=XR_FREQUENCY_UNSPECIFIED;pulse.amplitude=float(tap&255)/255;
  apply(session,&info,reinterpret_cast<const XrHapticBaseHeader*>(&pulse));
 }
} rangeBridge;
