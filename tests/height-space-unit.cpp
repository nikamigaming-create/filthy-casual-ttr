#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <atomic>
#include <cstdio>
#include <cassert>
#include "openxr.h"
#include "height_layer.hpp"
using namespace height_layer;
static uintptr_t serial=10;static XrSpace seen;static XrTime timeSeen;static const void* chainSeen;
static bool failCreate=false;static unsigned destroyed=0;
static XrResult XRAPI_CALL make(XrSession,const XrReferenceSpaceCreateInfo*,XrSpace* out){if(failCreate)return XR_ERROR_RUNTIME_FAILURE;*out=(XrSpace)++serial;return XR_SUCCESS;}
static XrResult XRAPI_CALL drop(XrSpace){++destroyed;return XR_SUCCESS;}
static XrResult XRAPI_CALL body(XrBodyTrackerFB,const XrBodyJointsLocateInfoFB* i,XrBodyJointLocationsFB* o){seen=i->baseSpace;timeSeen=i->time;chainSeen=i->next;o->isActive=XR_FALSE;return XR_SESSION_LOSS_PENDING;}
static XrResult XRAPI_CALL hand(XrHandTrackerEXT,const XrHandJointsLocateInfoEXT* i,XrHandJointLocationsEXT* o){seen=i->baseSpace;timeSeen=i->time;chainSeen=i->next;o->isActive=XR_FALSE;return XR_ERROR_TIME_INVALID;}
static XrResult XRAPI_CALL space(XrSpace,XrSpace b,XrTime t,XrSpaceLocation*){seen=b;timeSeen=t;return XR_SUCCESS;}
int main(){
 create=make;destroy=drop;locateBody=body;locateHand=hand;locateSpace=space;
 XrReferenceSpaceCreateInfo ci{XR_TYPE_REFERENCE_SPACE_CREATE_INFO};ci.referenceSpaceType=XR_REFERENCE_SPACE_TYPE_STAGE;ci.poseInReferenceSpace.orientation.w=1;
 XrSpace logical;assert(onCreate((XrSession)1,&ci,&logical)==XR_SUCCESS);int chain=7;
 XrBodyJointsLocateInfoFB bi{XR_TYPE_BODY_JOINTS_LOCATE_INFO_FB,&chain,logical,12345};XrBodyJointLocationsFB bo{XR_TYPE_BODY_JOINT_LOCATIONS_FB};
 XrHandJointsLocateInfoEXT hi{XR_TYPE_HAND_JOINTS_LOCATE_INFO_EXT,&chain,logical,12345};XrHandJointLocationsEXT ho{XR_TYPE_HAND_JOINT_LOCATIONS_EXT};
 for(float offset:{.55f,.9f,0.f,-.2f,.55f}){
  applyTarget(offset);auto physical=resolve(logical);assert(physical!=logical);assert(applied==offset);
  assert(onLocateBody((XrBodyTrackerFB)2,&bi,&bo)==XR_SESSION_LOSS_PENDING);assert(seen==physical&&timeSeen==12345&&chainSeen==&chain);assert(bi.baseSpace==logical);
  assert(onLocateHand((XrHandTrackerEXT)3,&hi,&ho)==XR_ERROR_TIME_INVALID);assert(seen==physical&&timeSeen==12345&&chainSeen==&chain);assert(hi.baseSpace==logical);
  XrSpaceLocation loc{XR_TYPE_SPACE_LOCATION};onLocateSpace((XrSpace)44,logical,12345,&loc);assert(seen==physical);
 }
 auto before=resolve(logical);failCreate=true;applyTarget(.7f);assert(resolve(logical)==before&&applied==.55f);failCreate=false;
 applyTarget(NAN);assert(resolve(logical)==before);bi.baseSpace=(XrSpace)99;onLocateBody((XrBodyTrackerFB)2,&bi,&bo);assert(seen==(XrSpace)99);
 onDestroy(logical);assert(refs.empty()&&destroyed==6);
 puts("PASS: joint/controller origins agree after repeated offsets/reset; unknown spaces, times, next chains, errors preserved; failed replacement atomic");
}
