#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <unordered_map>
#include <string>
#include "openxr.h"
#include "openxr_loader_negotiation.h"
#include "height_layer.hpp"
#include "text_overlay.hpp"
namespace {
 PFN_xrGetInstanceProcAddr nextGipa=nullptr;
 XrInstance currentInstance=XR_NULL_HANDLE;
 PFN_xrCreateAction createAction=nullptr;
 PFN_xrDestroyAction destroyAction=nullptr;
 PFN_xrGetActionStateBoolean getBool=nullptr;
 PFN_xrGetActionStateFloat getFloat=nullptr;
 PFN_xrGetActionStateVector2f getVector=nullptr;
 PFN_xrPathToString pathString=nullptr;
 PFN_xrDestroyInstance destroyInstance=nullptr;
 std::mutex mapMutex;
 std::unordered_map<XrAction,std::string> names;
 std::unordered_map<XrPath,int> hands;
 using Filter=uint32_t(__cdecl*)(const char*,int,int,float,float);
 Filter bridge(){auto module=GetModuleHandleW(L"SeatedControls.dll");return module?reinterpret_cast<Filter>(GetProcAddress(module,"SC_Input")):nullptr;}
 std::string actionName(XrAction a){std::lock_guard<std::mutex> lock(mapMutex);auto i=names.find(a);return i==names.end()?"":i->second;}
 int hand(XrPath p){
  {std::lock_guard<std::mutex> lock(mapMutex);auto i=hands.find(p);if(i!=hands.end())return i->second;}
  char path[XR_MAX_PATH_LENGTH]{};uint32_t count=0;int h=-1;
  if(pathString&&XR_SUCCEEDED(pathString(currentInstance,p,sizeof(path),&count,path))){if(!strcmp(path,"/user/hand/left"))h=0;if(!strcmp(path,"/user/hand/right"))h=1;}
  std::lock_guard<std::mutex> lock(mapMutex);hands[p]=h;return h;
 }
 XrResult XRAPI_CALL onCreateAction(XrActionSet s,const XrActionCreateInfo* info,XrAction* out){auto r=createAction(s,info,out);if(XR_SUCCEEDED(r)){std::lock_guard<std::mutex> lock(mapMutex);names[*out]=info->actionName;}return r;}
 XrResult XRAPI_CALL onDestroyAction(XrAction a){auto r=destroyAction(a);if(XR_SUCCEEDED(r)){std::lock_guard<std::mutex> lock(mapMutex);names.erase(a);}return r;}
 XrResult XRAPI_CALL onBoolean(XrSession s,const XrActionStateGetInfo* info,XrActionStateBoolean* out){
  auto r=getBool(s,info,out);if(XR_SUCCEEDED(r)){auto fn=bridge();auto n=actionName(info->action);int h=hand(info->subactionPath);if(fn&&h>=0&&fn(n.c_str(),h,out->isActive?8:0,out->isActive?float(out->currentState):0,0)){out->currentState=XR_FALSE;out->changedSinceLastSync=XR_FALSE;}}return r;
 }
 XrResult XRAPI_CALL onFloat(XrSession s,const XrActionStateGetInfo* info,XrActionStateFloat* out){
  auto r=getFloat(s,info,out);if(XR_SUCCEEDED(r)){auto fn=bridge();auto n=actionName(info->action);int h=hand(info->subactionPath);if(fn&&h>=0){auto mode=fn(n.c_str(),h,out->isActive?9:1,out->isActive?out->currentState:0,0);if(mode){out->currentState=mode==2?1.0f:0.0f;out->changedSinceLastSync=XR_FALSE;}}}return r;
 }
 XrResult XRAPI_CALL onVector(XrSession s,const XrActionStateGetInfo* info,XrActionStateVector2f* out){
  auto r=getVector(s,info,out);if(XR_SUCCEEDED(r)){auto fn=bridge();auto n=actionName(info->action);int h=hand(info->subactionPath);if(fn&&h>=0&&fn(n.c_str(),h,out->isActive?10:2,out->isActive?out->currentState.x:0,out->isActive?out->currentState.y:0)){out->currentState={0,0};out->changedSinceLastSync=XR_FALSE;}}return r;
 }
 XrResult XRAPI_CALL onDestroyInstance(XrInstance i){auto r=destroyInstance(i);if(XR_SUCCEEDED(r)){std::lock_guard<std::mutex> lock(mapMutex);names.clear();hands.clear();currentInstance=XR_NULL_HANDLE;}return r;}
 XrResult XRAPI_CALL gipa(XrInstance i,const char* name,PFN_xrVoidFunction* out){
  if(!name||!out)return XR_ERROR_VALIDATION_FAILURE;
  if(!strcmp(name,"xrGetInstanceProcAddr")){*out=(PFN_xrVoidFunction)gipa;return XR_SUCCESS;}
  if(!nextGipa)return XR_ERROR_INITIALIZATION_FAILED;
  auto r=nextGipa(i,name,out);if(XR_FAILED(r))return r;
  #define WRAP(n,real,wrapper) if(!strcmp(name,n)){real=reinterpret_cast<decltype(real)>(*out);*out=(PFN_xrVoidFunction)wrapper;}
  WRAP("xrCreateAction",createAction,onCreateAction)
  WRAP("xrDestroyAction",destroyAction,onDestroyAction)
  WRAP("xrGetActionStateBoolean",getBool,onBoolean)
  WRAP("xrGetActionStateFloat",getFloat,onFloat)
  WRAP("xrGetActionStateVector2f",getVector,onVector)
  WRAP("xrDestroyInstance",destroyInstance,onDestroyInstance)
  WRAP("xrCreateSession",overlay::createSession,overlay::onCreateSession)
  WRAP("xrDestroySession",height_layer::realDestroySession,height_layer::onDestroySession)
  WRAP("xrEndFrame",height_layer::realEnd,height_layer::onEndFrame)
  WRAP("xrCreateReferenceSpace",height_layer::create,height_layer::onCreate)
  WRAP("xrDestroySpace",height_layer::destroy,height_layer::onDestroy)
  WRAP("xrLocateSpace",height_layer::locateSpace,height_layer::onLocateSpace)
  WRAP("xrLocateViews",height_layer::locateViews,height_layer::onLocateViews)
  WRAP("xrWaitFrame",height_layer::waitFrame,height_layer::onWaitFrame)
  #undef WRAP
  return r;
 }
 XrResult XRAPI_CALL createLayer(const XrInstanceCreateInfo* info,const XrApiLayerCreateInfo* layerInfo,XrInstance* instance){
  if(!layerInfo||!layerInfo->nextInfo||!instance)return XR_ERROR_INITIALIZATION_FAILED;
  const auto* n=layerInfo->nextInfo;nextGipa=n->nextGetInstanceProcAddr;
  XrApiLayerCreateInfo chained=*layerInfo;chained.nextInfo=n->next;
  auto r=n->nextCreateApiLayerInstance(info,&chained,instance);
  if(XR_SUCCEEDED(r)){currentInstance=*instance;nextGipa(*instance,"xrPathToString",(PFN_xrVoidFunction*)&pathString);overlay::init(nextGipa,*instance);height_layer::init(nextGipa,*instance);height_layer::forwardEnd=overlay::onEndFrame;height_layer::forwardDestroySession=overlay::onDestroySession;}
  return r;
 }
}
extern "C" __declspec(dllexport) XrResult XRAPI_CALL xrNegotiateLoaderApiLayerInterface(const XrNegotiateLoaderInfo* info,const char* name,XrNegotiateApiLayerRequest* request){
 if(!info||!name||strcmp(name,"XR_APILAYER_LOCAL_seated_controls")||!request||info->minInterfaceVersion>1||info->maxInterfaceVersion<1)return XR_ERROR_INITIALIZATION_FAILED;
 request->layerInterfaceVersion=1;request->layerApiVersion=XR_MAKE_VERSION(1,0,0);request->getInstanceProcAddr=gipa;request->createApiLayerInstance=createLayer;return XR_SUCCESS;
}
