// bvr_xrsim32: action sets, actions, interaction profiles, and action state.
//
// The binding table below is the sim's contract with core/vr/openxr_input.cpp.
// It carries the whole oculus/touch_controller component list, not only the 19
// paths the mod binds today, so that a binding the mod ADDS later is validated
// rather than silently ignored - an unknown path returns PATH_UNSUPPORTED and
// logs the exact string, which is the sim catching a typo a real runtime would
// swallow.

#include "xrsim_internal.h"

#include <cstring>

namespace xrsim {
namespace {

std::mutex g_mutex;
SimActionSet g_sets[kMaxActionSets];
SimAction g_actions[kMaxActions];
bool g_attached = false;
XrPath g_profileTouch = XR_NULL_PATH;
XrPath g_profileSimple = XR_NULL_PATH;
int g_selectedProfile = 0;
uint64_t g_lastSyncFrame = 0;

struct BindingEntry {
    const char* path;
    VirtualControl control;  // VC_NONE = a real profile path we accept but do not drive
    int hand;
    XrActionType type;
};

// Component validity comes from Khronos XML and Valve Frame definitions.
const BindingEntry k_touch[]={
{"/user/hand/left/input/x/click",VC_BTN_X,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/x/touch",VC_TOUCH_PRIMARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/click",VC_BTN_Y,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/touch",VC_TOUCH_SECONDARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/menu/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/click",VC_BTN_A,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/touch",VC_TOUCH_PRIMARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/click",VC_BTN_B,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/touch",VC_TOUCH_SECONDARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/system/click",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/value",VC_SQUEEZE_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/squeeze/value",VC_SQUEEZE_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/touch",VC_TOUCH_INDEX_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/touch",VC_TOUCH_INDEX_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/thumbstick",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/thumbstick/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick/touch",VC_TOUCH_STICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/touch",VC_TOUCH_STICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbrest/touch",VC_REST_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbrest/touch",VC_REST_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
const BindingEntry k_plus[]={
{"/user/hand/left/input/x/click",VC_BTN_X,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/x/touch",VC_TOUCH_PRIMARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/click",VC_BTN_Y,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/touch",VC_TOUCH_SECONDARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/menu/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/click",VC_BTN_A,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/touch",VC_TOUCH_PRIMARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/click",VC_BTN_B,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/touch",VC_TOUCH_SECONDARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/system/click",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/value",VC_SQUEEZE_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/squeeze/value",VC_SQUEEZE_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/touch",VC_TOUCH_INDEX_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/touch",VC_TOUCH_INDEX_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/thumbstick",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/thumbstick/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick/touch",VC_TOUCH_STICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/touch",VC_TOUCH_STICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbrest/touch",VC_REST_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbrest/touch",VC_REST_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/left/input/thumb_meta/proximity_meta",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumb_meta/proximity_meta",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/proximity_meta",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/proximity_meta",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/curl_meta",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/curl_meta",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/slide_meta",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/slide_meta",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/force",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/force",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
};
const BindingEntry k_pro[]={
{"/user/hand/left/input/x/click",VC_BTN_X,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/x/touch",VC_TOUCH_PRIMARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/click",VC_BTN_Y,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/touch",VC_TOUCH_SECONDARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/menu/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/click",VC_BTN_A,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/touch",VC_TOUCH_PRIMARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/click",VC_BTN_B,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/touch",VC_TOUCH_SECONDARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/system/click",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/value",VC_SQUEEZE_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/squeeze/value",VC_SQUEEZE_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/touch",VC_TOUCH_INDEX_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/touch",VC_TOUCH_INDEX_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/thumbstick",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/thumbstick/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick/touch",VC_TOUCH_STICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/touch",VC_TOUCH_STICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbrest/touch",VC_REST_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbrest/touch",VC_REST_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/left/input/thumbrest/force",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbrest/force",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/stylus_fb/force",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/stylus_fb/force",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/curl_fb",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/curl_fb",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/slide_fb",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/slide_fb",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumb_fb/proximity_fb",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumb_fb/proximity_fb",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/proximity_fb",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/proximity_fb",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/output/haptic_trigger_fb",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic_trigger_fb",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/left/output/haptic_thumb_fb",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic_thumb_fb",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
const BindingEntry k_index[]={
{"/user/hand/left/input/system/click",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/system/click",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/system/touch",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/system/touch",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/a/click",VC_BTN_X,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/click",VC_BTN_A,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/a/touch",VC_TOUCH_PRIMARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/touch",VC_TOUCH_PRIMARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/b/click",VC_BTN_Y,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/click",VC_BTN_B,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/b/touch",VC_TOUCH_SECONDARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/touch",VC_TOUCH_SECONDARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/value",VC_SQUEEZE_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/squeeze/value",VC_SQUEEZE_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/squeeze/force",static_cast<VirtualControl>(64+42),0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/squeeze/force",static_cast<VirtualControl>(64+43),1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/click",static_cast<VirtualControl>(64+66),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/click",static_cast<VirtualControl>(64+67),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/touch",VC_TOUCH_INDEX_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/touch",VC_TOUCH_INDEX_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/thumbstick",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/thumbstick/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick/touch",VC_TOUCH_STICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/touch",VC_TOUCH_STICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trackpad",static_cast<VirtualControl>(64+34),0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/trackpad",static_cast<VirtualControl>(64+38),1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/trackpad/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trackpad/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trackpad/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad/force",static_cast<VirtualControl>(64+44),0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trackpad/force",static_cast<VirtualControl>(64+45),1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad/touch",static_cast<VirtualControl>(64+32),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trackpad/touch",static_cast<VirtualControl>(64+33),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
const BindingEntry k_vive[]={
{"/user/hand/left/input/system/click",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/system/click",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/click",VC_SQUEEZE_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/squeeze/click",VC_SQUEEZE_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/menu/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/menu/click",static_cast<VirtualControl>(64+29),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/click",static_cast<VirtualControl>(64+66),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/click",static_cast<VirtualControl>(64+67),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/trackpad",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/trackpad/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trackpad/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trackpad/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trackpad/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trackpad/touch",static_cast<VirtualControl>(64+32),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trackpad/touch",static_cast<VirtualControl>(64+33),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
const BindingEntry k_wmr[]={
{"/user/hand/left/input/menu/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/menu/click",static_cast<VirtualControl>(64+29),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/click",VC_SQUEEZE_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/squeeze/click",VC_SQUEEZE_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/thumbstick",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/thumbstick/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trackpad",static_cast<VirtualControl>(64+34),0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/trackpad",static_cast<VirtualControl>(64+38),1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/trackpad/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trackpad/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trackpad/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trackpad/click",static_cast<VirtualControl>(64+30),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trackpad/click",static_cast<VirtualControl>(64+31),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trackpad/touch",static_cast<VirtualControl>(64+32),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trackpad/touch",static_cast<VirtualControl>(64+33),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
const BindingEntry k_pico[]={
{"/user/hand/left/input/x/click",VC_BTN_X,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/x/touch",VC_TOUCH_PRIMARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/click",VC_BTN_Y,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/menu/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/y/touch",VC_TOUCH_SECONDARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/click",VC_BTN_A,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/touch",VC_TOUCH_PRIMARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/click",VC_BTN_B,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/touch",VC_TOUCH_SECONDARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/system/click",VC_NONE,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/system/click",VC_NONE,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/click",static_cast<VirtualControl>(64+68),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/squeeze/click",static_cast<VirtualControl>(64+69),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/value",VC_SQUEEZE_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/squeeze/value",VC_SQUEEZE_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/trigger/click",static_cast<VirtualControl>(64+66),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/click",static_cast<VirtualControl>(64+67),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/touch",VC_TOUCH_INDEX_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/touch",VC_TOUCH_INDEX_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/thumbstick",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/thumbstick/x",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/x",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/y",VC_NONE,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/thumbstick/y",VC_NONE,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/thumbstick/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick/touch",VC_TOUCH_STICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/touch",VC_TOUCH_STICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
const BindingEntry k_frame[]={
{"/user/hand/left/input/trigger/value",VC_TRIGGER_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/squeeze/value",VC_SQUEEZE_L,0,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/left/input/dpad_down/click",static_cast<VirtualControl>(64+49),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/dpad_left/click",static_cast<VirtualControl>(64+50),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick/click",VC_CLICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/value",VC_TRIGGER_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/squeeze/value",VC_SQUEEZE_R,1,XR_ACTION_TYPE_FLOAT_INPUT},
{"/user/hand/right/input/a/click",VC_BTN_A,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/click",VC_BTN_B,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/click",VC_CLICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/view/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/thumbstick",VC_STICK_L,0,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/right/input/thumbstick",VC_STICK_R,1,XR_ACTION_TYPE_VECTOR2F_INPUT},
{"/user/hand/left/input/thumbstick/touch",VC_TOUCH_STICK_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/thumbstick/touch",VC_TOUCH_STICK_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/dpad_down/touch",VC_TOUCH_PRIMARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/dpad_left/touch",VC_TOUCH_SECONDARY_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/a/touch",VC_TOUCH_PRIMARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/b/touch",VC_TOUCH_SECONDARY_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/touch",VC_TOUCH_INDEX_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/touch",VC_TOUCH_INDEX_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/menu/click",static_cast<VirtualControl>(64+29),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/shoulder/click",static_cast<VirtualControl>(64+46),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/shoulder/click",static_cast<VirtualControl>(64+47),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/dpad_up/click",static_cast<VirtualControl>(64+48),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/dpad_right/click",static_cast<VirtualControl>(64+51),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/x/click",static_cast<VirtualControl>(64+52),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/y/click",static_cast<VirtualControl>(64+53),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/touch",static_cast<VirtualControl>(64+54),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/squeeze/touch",static_cast<VirtualControl>(64+55),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/shoulder/touch",static_cast<VirtualControl>(64+56),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/shoulder/touch",static_cast<VirtualControl>(64+57),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/dpad_up/touch",static_cast<VirtualControl>(64+58),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/dpad_right/touch",static_cast<VirtualControl>(64+61),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/x/touch",static_cast<VirtualControl>(64+62),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/y/touch",static_cast<VirtualControl>(64+63),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/view/touch",static_cast<VirtualControl>(64+64),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/menu/touch",static_cast<VirtualControl>(64+65),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/trigger/click",static_cast<VirtualControl>(64+66),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/trigger/click",static_cast<VirtualControl>(64+67),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/squeeze/click",static_cast<VirtualControl>(64+68),0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/squeeze/click",static_cast<VirtualControl>(64+69),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
const BindingEntry k_simple[]={
{"/user/hand/left/input/select/click",VC_TRIGGER_L,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/select/click",VC_TRIGGER_R,1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/menu/click",VC_MENU,0,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/right/input/menu/click",static_cast<VirtualControl>(64+29),1,XR_ACTION_TYPE_BOOLEAN_INPUT},
{"/user/hand/left/input/grip/pose",VC_POSE_GRIP_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/grip/pose",VC_POSE_GRIP_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/input/aim/pose",VC_POSE_AIM_L,0,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/right/input/aim/pose",VC_POSE_AIM_R,1,XR_ACTION_TYPE_POSE_INPUT},
{"/user/hand/left/output/haptic",VC_NONE,0,XR_ACTION_TYPE_VIBRATION_OUTPUT},
{"/user/hand/right/output/haptic",VC_NONE,1,XR_ACTION_TYPE_VIBRATION_OUTPUT},
};
struct ProfileEntry {const char* profile;const char* shortName;const BindingEntry* table;size_t n;};
const ProfileEntry kProfiles[]={
{"/interaction_profiles/oculus/touch_controller","touch",k_touch,sizeof(k_touch)/sizeof(BindingEntry)},
{"/interaction_profiles/meta/touch_controller_plus","plus",k_plus,sizeof(k_plus)/sizeof(BindingEntry)},
{"/interaction_profiles/facebook/touch_controller_pro","pro",k_pro,sizeof(k_pro)/sizeof(BindingEntry)},
{"/interaction_profiles/valve/index_controller","index",k_index,sizeof(k_index)/sizeof(BindingEntry)},
{"/interaction_profiles/htc/vive_controller","vive",k_vive,sizeof(k_vive)/sizeof(BindingEntry)},
{"/interaction_profiles/microsoft/motion_controller","wmr",k_wmr,sizeof(k_wmr)/sizeof(BindingEntry)},
{"/interaction_profiles/bytedance/pico4_controller","pico",k_pico,sizeof(k_pico)/sizeof(BindingEntry)},
{"/interaction_profiles/valve/frame_controller_valve","frame",k_frame,sizeof(k_frame)/sizeof(BindingEntry)},
{"/interaction_profiles/khr/simple_controller","simple",k_simple,sizeof(k_simple)/sizeof(BindingEntry)},
};

const BindingEntry* find_binding(const BindingEntry* table, size_t n, const char* path) {
    for (size_t i = 0; i < n; ++i)
        if (strcmp(table[i].path, path) == 0) return &table[i];
    return nullptr;
}

bool control_is_pose(VirtualControl c) {
    return c == VC_POSE_GRIP_L || c == VC_POSE_GRIP_R || c == VC_POSE_AIM_L || c == VC_POSE_AIM_R;
}

// Read a control out of the committed rig. One place, so xrGetActionState* is a
// table read and cannot disagree with what the capture JSON reports.
float control_float(const Rig& rig, VirtualControl c) {
    if(int(c)>=64&&int(c)<134)return rig.extra[int(c)-64];
    switch (c) {
    case VC_TRIGGER_L: return rig.trigger[0];
    case VC_TRIGGER_R: return rig.trigger[1];
    case VC_SQUEEZE_L: return rig.squeeze[0];
    case VC_SQUEEZE_R: return rig.squeeze[1];
    default: return 0.0f;
    }
}

bool control_bool(const Rig& rig, VirtualControl c) {
    if(int(c)>=64&&int(c)<134)return rig.extra[int(c)-64]>.55f;
    if(c==VC_TRIGGER_L||c==VC_TRIGGER_R||c==VC_SQUEEZE_L||c==VC_SQUEEZE_R)return control_float(rig,c)>.55f;
    switch (c) {
    case VC_BTN_A: return rig.btnA;
    case VC_BTN_B: return rig.btnB;
    case VC_BTN_X: return rig.btnX;
    case VC_BTN_Y: return rig.btnY;
    case VC_MENU: return rig.menu;
    case VC_CLICK_L: return rig.click[0];
    case VC_CLICK_R: return rig.click[1];
    case VC_REST_L: return rig.rest[0];
    case VC_REST_R: return rig.rest[1];
    case VC_TOUCH_INDEX_L: return rig.touch[0][0];
    case VC_TOUCH_INDEX_R: return rig.touch[1][0];
    case VC_TOUCH_PRIMARY_L: return rig.touch[0][1];
    case VC_TOUCH_PRIMARY_R: return rig.touch[1][1];
    case VC_TOUCH_SECONDARY_L: return rig.touch[0][2];
    case VC_TOUCH_SECONDARY_R: return rig.touch[1][2];
    case VC_TOUCH_STICK_L: return rig.touch[0][3];
    case VC_TOUCH_STICK_R: return rig.touch[1][3];
    default: return false;
    }
}

} // namespace

SimAction* action_get(XrAction h) {
    if (h == XR_NULL_HANDLE || handle_type(h) != HT_ACTION) return nullptr;
    const uint32_t i = handle_index(h);
    if (i >= kMaxActions) return nullptr;
    SimAction& a = g_actions[i];
    if (!a.used || a.gen != handle_gen(h)) return nullptr;
    return &a;
}

SimAction* action_get_by_index(uint32_t index) {
    if (index >= kMaxActions) return nullptr;
    SimAction& a = g_actions[index];
    return a.used ? &a : nullptr;
}

bool actions_attached() {
    std::lock_guard<std::mutex> lock(g_mutex);
    return g_attached;
}

void actions_reset_session() {
    std::lock_guard<std::mutex> lock(g_mutex);
    // Action sets survive a session (they belong to the instance), so only the
    // attachment is cleared. The mod re-attaches the SAME set to a new session
    // after a teardown and re-bring-up, and that must be accepted.
    g_attached = false;
    for (auto& s : g_sets)
        if (s.used) s.attached = false;
}

void actions_set_profile(const char* name) {
    std::lock_guard<std::mutex> lock(g_mutex);
    for(int i=0;i<9;i++)if(!strcmp(name,kProfiles[i].shortName)){
        g_selectedProfile=i;
        for(auto&a:g_actions)if(a.used){a.handControl[0]=a.profileControls[i][0];a.handControl[1]=a.profileControls[i][1];a.control=a.handControl[a.hand==1?1:0];}
        XRSIM_LOG("xrsim: active controller profile %s",name);return;
    }
}

// ---------------------------------------------------------------------------
// Creation
// ---------------------------------------------------------------------------

static XrResult impl_CreateActionSet(XrInstance instance, const XrActionSetCreateInfo* info,
                                     XrActionSet* out) noexcept {
    if (!valid_instance(instance)) return XR_ERROR_HANDLE_INVALID;
    if (!info || !out) return XR_ERROR_VALIDATION_FAILURE;
    std::lock_guard<std::mutex> lock(g_mutex);
    for (uint32_t i = 0; i < kMaxActionSets; ++i) {
        if (g_sets[i].used) continue;
        const uint32_t gen = g_sets[i].gen + 1;
        g_sets[i] = SimActionSet{};
        g_sets[i].used = true;
        g_sets[i].gen = gen;
        strcpy_s(g_sets[i].name, info->actionSetName);
        *out = static_cast<XrActionSet>(make_handle(HT_ACTIONSET, i, gen));
        XRSIM_LOG("xrsim: action set '%s' created", info->actionSetName);
        return XR_SUCCESS;
    }
    return XR_ERROR_LIMIT_REACHED;
}

static XrResult impl_DestroyActionSet(XrActionSet handle) noexcept {
    std::lock_guard<std::mutex> lock(g_mutex);
    if (handle == XR_NULL_HANDLE || handle_type(handle) != HT_ACTIONSET)
        return XR_ERROR_HANDLE_INVALID;
    const uint32_t i = handle_index(handle);
    if (i >= kMaxActionSets || !g_sets[i].used || g_sets[i].gen != handle_gen(handle))
        return XR_ERROR_HANDLE_INVALID;
    g_sets[i].used = false;
    for (auto& a : g_actions)
        if (a.used && a.setIndex == i) a.used = false;
    return XR_SUCCESS;
}

static XrResult impl_CreateAction(XrActionSet setHandle, const XrActionCreateInfo* info,
                                  XrAction* out) noexcept {
    if (!info || !out) return XR_ERROR_VALIDATION_FAILURE;
    std::lock_guard<std::mutex> lock(g_mutex);
    if (setHandle == XR_NULL_HANDLE || handle_type(setHandle) != HT_ACTIONSET)
        return XR_ERROR_HANDLE_INVALID;
    const uint32_t si = handle_index(setHandle);
    if (si >= kMaxActionSets || !g_sets[si].used || g_sets[si].gen != handle_gen(setHandle))
        return XR_ERROR_HANDLE_INVALID;
    if (g_sets[si].attached) return XR_ERROR_ACTIONSETS_ALREADY_ATTACHED;

    for (uint32_t i = 0; i < kMaxActions; ++i) {
        if (g_actions[i].used) continue;
        const uint32_t gen = g_actions[i].gen + 1;
        g_actions[i] = SimAction{};
        g_actions[i].used = true;
        g_actions[i].gen = gen;
        g_actions[i].setIndex = si;
        g_actions[i].type = info->actionType;
        strcpy_s(g_actions[i].name, info->actionName);
        *out = static_cast<XrAction>(make_handle(HT_ACTION, i, gen));
        return XR_SUCCESS;
    }
    return XR_ERROR_LIMIT_REACHED;
}

static XrResult impl_DestroyAction(XrAction handle) noexcept {
    std::lock_guard<std::mutex> lock(g_mutex);
    SimAction* a = action_get(handle);
    if (!a) return XR_ERROR_HANDLE_INVALID;
    a->used = false;
    return XR_SUCCESS;
}

// ---------------------------------------------------------------------------
// Bindings
// ---------------------------------------------------------------------------

static XrResult impl_SuggestInteractionProfileBindings(
    XrInstance instance, const XrInteractionProfileSuggestedBinding* info) noexcept {
    if (!valid_instance(instance)) return XR_ERROR_HANDLE_INVALID;
    if (!info) return XR_ERROR_VALIDATION_FAILURE;

    const char* profile = path_str(info->interactionProfile);
    const ProfileEntry* pe = nullptr;
    for (const ProfileEntry& cand : kProfiles) {
        if (profile && strcmp(profile, cand.profile) == 0) {
            pe = &cand;
            break;
        }
    }
    if (!pe) {
        XRSIM_LOG("xrsim: interaction profile '%s' is not supported by this runtime",
                  profile ? profile : "(null)");
        return XR_ERROR_PATH_UNSUPPORTED;
    }

    std::lock_guard<std::mutex> lock(g_mutex);
    if (g_attached) return XR_ERROR_ACTIONSETS_ALREADY_ATTACHED;

    uint32_t bound = 0;
    for (uint32_t i = 0; i < info->countSuggestedBindings; ++i) {
        const XrActionSuggestedBinding& b = info->suggestedBindings[i];
        const char* p = path_str(b.binding);
        const BindingEntry* e = find_binding(pe->table, pe->n, p ? p : "");
        if (!e) {
            XRSIM_LOG("xrsim: binding path '%s' is not on the %s profile - REJECTED",
                      p ? p : "(null)", pe->shortName);
            return XR_ERROR_PATH_UNSUPPORTED;
        }
        SimAction* a = action_get(b.action);
        if (!a) return XR_ERROR_HANDLE_INVALID;

        const bool scalar=e->type==XR_ACTION_TYPE_BOOLEAN_INPUT||e->type==XR_ACTION_TYPE_FLOAT_INPUT;
        const bool actionScalar=a->type==XR_ACTION_TYPE_BOOLEAN_INPUT||a->type==XR_ACTION_TYPE_FLOAT_INPUT;
        if(a->type!=e->type&&!(scalar&&actionScalar))return XR_ERROR_ACTION_TYPE_MISMATCH;
        const int profileIndex=int(pe-kProfiles);
        a->profileControls[profileIndex][e->hand]=e->control;
        if(profileIndex==g_selectedProfile){a->handControl[e->hand]=e->control;a->control=e->control;a->hand=e->hand;}
        if (e->control != VC_NONE) ++bound;
    }

    XRSIM_LOG("xrsim: %u binding(s) suggested on the %s profile, %u driven",
              info->countSuggestedBindings, pe->shortName, bound);
    return XR_SUCCESS;
}

static XrResult impl_AttachSessionActionSets(XrSession session,
                                             const XrSessionActionSetsAttachInfo* info) noexcept {
    if (!session_valid(session)) return XR_ERROR_HANDLE_INVALID;
    if (!info) return XR_ERROR_VALIDATION_FAILURE;
    if (g.hazards.attachFail) return XR_ERROR_RUNTIME_FAILURE;

    std::lock_guard<std::mutex> lock(g_mutex);
    if (g_attached) return XR_ERROR_ACTIONSETS_ALREADY_ATTACHED;
    for (uint32_t i = 0; i < info->countActionSets; ++i) {
        const XrActionSet h = info->actionSets[i];
        if (h == XR_NULL_HANDLE || handle_type(h) != HT_ACTIONSET) return XR_ERROR_HANDLE_INVALID;
        const uint32_t si = handle_index(h);
        if (si >= kMaxActionSets || !g_sets[si].used || g_sets[si].gen != handle_gen(h))
            return XR_ERROR_HANDLE_INVALID;
        g_sets[si].attached = true;
    }
    g_attached = true;

    // Emit the profile-changed event a real runtime sends once bindings resolve.
    XrEventDataBuffer buf{};
    auto* ev = reinterpret_cast<XrEventDataInteractionProfileChanged*>(&buf);
    ev->type = XR_TYPE_EVENT_DATA_INTERACTION_PROFILE_CHANGED;
    ev->session = session;
    queue_event(buf);

    XRSIM_LOG("xrsim: action set(s) attached to the session");
    return XR_SUCCESS;
}

static XrResult impl_GetCurrentInteractionProfile(XrSession session, XrPath,
                                                  XrInteractionProfileState* state) noexcept {
    if (!session_valid(session)) return XR_ERROR_HANDLE_INVALID;
    if (!state) return XR_ERROR_VALIDATION_FAILURE;
    std::lock_guard<std::mutex> lock(g_mutex);
    if (!g_attached) return XR_ERROR_ACTIONSET_NOT_ATTACHED;
    if (g_profileTouch == XR_NULL_PATH)
        g_profileTouch = path_intern("/interaction_profiles/oculus/touch_controller");
    if (g_profileSimple == XR_NULL_PATH)
        g_profileSimple = path_intern("/interaction_profiles/khr/simple_controller");
    state->interactionProfile = path_intern(kProfiles[g_selectedProfile].profile);
    return XR_SUCCESS;
}

// ---------------------------------------------------------------------------
// Sync and state
// ---------------------------------------------------------------------------

static XrResult impl_SyncActions(XrSession session, const XrActionsSyncInfo*) noexcept {
    if (!session_valid(session)) return XR_ERROR_HANDLE_INVALID;
    if (!actions_attached()) return XR_ERROR_ACTIONSET_NOT_ATTACHED;
    if (!session_is_running()) return XR_ERROR_SESSION_NOT_RUNNING;

    g_lastSyncFrame = snapshot().index;

    // XR_SESSION_NOT_FOCUSED is a SUCCESS-class code (8). The mod checks for it
    // BEFORE its XR_FAILED test and treats it as success, publishing a zeroed
    // pad and invalidating its hand slots - that behaviour is exactly what the
    // `focus lose` hazard is meant to exercise, so returning it faithfully is
    // the whole point.
    if (current_session_state() != XR_SESSION_STATE_FOCUSED) return XR_SESSION_NOT_FOCUSED;
    return XR_SUCCESS;
}

namespace {

// Common preamble for the four state getters.
XrResult resolve(XrSession session, const XrActionStateGetInfo* info, SimAction** out) {
    if (!session_valid(session)) return XR_ERROR_HANDLE_INVALID;
    if (!info) return XR_ERROR_VALIDATION_FAILURE;
    if (!actions_attached()) return XR_ERROR_ACTIONSET_NOT_ATTACHED;
    SimAction* a = action_get(info->action);
    if (!a) return XR_ERROR_HANDLE_INVALID;
    *out = a;
    return XR_SUCCESS;
}

bool inputs_live() { return current_session_state() == XR_SESSION_STATE_FOCUSED; }

VirtualControl subaction_control(const SimAction& action, XrPath path) {
    if(path==XR_NULL_PATH)return action.control;
    const char* p=path_str(path);
    if(!strcmp(p,"/user/hand/left"))return action.handControl[0];
    if(!strcmp(p,"/user/hand/right"))return action.handControl[1];
    return VC_NONE;
}

} // namespace

static XrResult impl_GetActionStateBoolean(XrSession session, const XrActionStateGetInfo* info,
                                           XrActionStateBoolean* state) noexcept {
    SimAction* a = nullptr;
    const XrResult r = resolve(session, info, &a);
    if (XR_FAILED(r)) return r;
    if (!state) return XR_ERROR_VALIDATION_FAILURE;
    if (a->type != XR_ACTION_TYPE_BOOLEAN_INPUT) return XR_ERROR_ACTION_TYPE_MISMATCH;

    const Rig& rig = committed_rig();
    const auto control=subaction_control(*a,info->subactionPath);
    const bool live = inputs_live() && control != VC_NONE;
    state->type = XR_TYPE_ACTION_STATE_BOOLEAN;
    state->isActive = live ? XR_TRUE : XR_FALSE;
    state->currentState = live && control_bool(rig, control) ? XR_TRUE : XR_FALSE;
    state->changedSinceLastSync = XR_FALSE;
    state->lastChangeTime = snapshot().displayTime;
    return XR_SUCCESS;
}

static XrResult impl_GetActionStateFloat(XrSession session, const XrActionStateGetInfo* info,
                                         XrActionStateFloat* state) noexcept {
    SimAction* a = nullptr;
    const XrResult r = resolve(session, info, &a);
    if (XR_FAILED(r)) return r;
    if (!state) return XR_ERROR_VALIDATION_FAILURE;
    if (a->type != XR_ACTION_TYPE_FLOAT_INPUT) return XR_ERROR_ACTION_TYPE_MISMATCH;

    const Rig& rig = committed_rig();
    const auto control=subaction_control(*a,info->subactionPath);
    const bool live = inputs_live() && control != VC_NONE;
    state->type = XR_TYPE_ACTION_STATE_FLOAT;
    state->isActive = live ? XR_TRUE : XR_FALSE;
    state->currentState = live ? ((control==VC_BTN_X||control==VC_BTN_A)?float(control_bool(rig,control)):control_float(rig,control)) : 0.0f;
    state->changedSinceLastSync = XR_FALSE;
    state->lastChangeTime = snapshot().displayTime;
    return XR_SUCCESS;
}

static XrResult impl_GetActionStateVector2f(XrSession session, const XrActionStateGetInfo* info,
                                            XrActionStateVector2f* state) noexcept {
    SimAction* a = nullptr;
    const XrResult r = resolve(session, info, &a);
    if (XR_FAILED(r)) return r;
    if (!state) return XR_ERROR_VALIDATION_FAILURE;
    if (a->type != XR_ACTION_TYPE_VECTOR2F_INPUT) return XR_ERROR_ACTION_TYPE_MISMATCH;

    const Rig& rig = committed_rig();
    const auto control=subaction_control(*a,info->subactionPath);
    const bool extra=int(control)==98||int(control)==102;
    const bool live = inputs_live() && (control == VC_STICK_L || control == VC_STICK_R || extra);
    const int hand = (control == VC_STICK_R) ? 1 : 0;
    state->type = XR_TYPE_ACTION_STATE_VECTOR2F;
    state->isActive = live ? XR_TRUE : XR_FALSE;
    // Raw, pre-deadzone. The mod applies its own radial deadzone and would
    // double-apply if the runtime helped.
    state->currentState.x = live ? (extra?rig.extra[int(control)-64+1]-rig.extra[int(control)-64]:rig.stick[hand][0]) : 0.0f;
    state->currentState.y = live ? (extra?rig.extra[int(control)-64+3]-rig.extra[int(control)-64+2]:rig.stick[hand][1]) : 0.0f;
    state->changedSinceLastSync = XR_FALSE;
    state->lastChangeTime = snapshot().displayTime;
    return XR_SUCCESS;
}

static XrResult impl_GetActionStatePose(XrSession session, const XrActionStateGetInfo* info,
                                        XrActionStatePose* state) noexcept {
    SimAction* a = nullptr;
    const XrResult r = resolve(session, info, &a);
    if (XR_FAILED(r)) return r;
    if (!state) return XR_ERROR_VALIDATION_FAILURE;
    if (a->type != XR_ACTION_TYPE_POSE_INPUT) return XR_ERROR_ACTION_TYPE_MISMATCH;

    const Rig& rig = committed_rig();
    const auto control=subaction_control(*a,info->subactionPath);
    const int hand = (control == VC_POSE_GRIP_R || control == VC_POSE_AIM_R) ? 1 : 0;
    const bool grip = control == VC_POSE_GRIP_L || control == VC_POSE_GRIP_R;
    const bool live = inputs_live() && control_is_pose(control) && rig.handValid[hand] && (!grip || !rig.gripLost[hand]);
    state->type = XR_TYPE_ACTION_STATE_POSE;
    state->isActive = live ? XR_TRUE : XR_FALSE;
    return XR_SUCCESS;
}

// ---------------------------------------------------------------------------
// Shims
// ---------------------------------------------------------------------------

XRAPI_ATTR XrResult XRAPI_CALL xrsim_CreateActionSet(XrInstance i, const XrActionSetCreateInfo* ci,
                                                     XrActionSet* o) {
    XRSIM_ENTRY(impl_CreateActionSet(i, ci, o), "CreateActionSet")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_DestroyActionSet(XrActionSet s) {
    XRSIM_ENTRY(impl_DestroyActionSet(s), "DestroyActionSet")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_CreateAction(XrActionSet s, const XrActionCreateInfo* ci,
                                                  XrAction* o) {
    XRSIM_ENTRY(impl_CreateAction(s, ci, o), "CreateAction")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_DestroyAction(XrAction a) {
    XRSIM_ENTRY(impl_DestroyAction(a), "DestroyAction")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_SuggestInteractionProfileBindings(
    XrInstance i, const XrInteractionProfileSuggestedBinding* b) {
    XRSIM_ENTRY(impl_SuggestInteractionProfileBindings(i, b), "SuggestInteractionProfileBindings")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_AttachSessionActionSets(
    XrSession s, const XrSessionActionSetsAttachInfo* i) {
    XRSIM_ENTRY(impl_AttachSessionActionSets(s, i), "AttachSessionActionSets")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_GetCurrentInteractionProfile(XrSession s, XrPath p,
                                                                  XrInteractionProfileState* st) {
    XRSIM_ENTRY(impl_GetCurrentInteractionProfile(s, p, st), "GetCurrentInteractionProfile")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_GetActionStateBoolean(XrSession s,
                                                           const XrActionStateGetInfo* i,
                                                           XrActionStateBoolean* st) {
    XRSIM_ENTRY(impl_GetActionStateBoolean(s, i, st), "GetActionStateBoolean")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_GetActionStateFloat(XrSession s, const XrActionStateGetInfo* i,
                                                         XrActionStateFloat* st) {
    XRSIM_ENTRY(impl_GetActionStateFloat(s, i, st), "GetActionStateFloat")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_GetActionStateVector2f(XrSession s,
                                                            const XrActionStateGetInfo* i,
                                                            XrActionStateVector2f* st) {
    XRSIM_ENTRY(impl_GetActionStateVector2f(s, i, st), "GetActionStateVector2f")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_GetActionStatePose(XrSession s, const XrActionStateGetInfo* i,
                                                        XrActionStatePose* st) {
    XRSIM_ENTRY(impl_GetActionStatePose(s, i, st), "GetActionStatePose")
}
XRAPI_ATTR XrResult XRAPI_CALL xrsim_SyncActions(XrSession s, const XrActionsSyncInfo* i) {
    XRSIM_ENTRY(impl_SyncActions(s, i), "SyncActions")
}

} // namespace xrsim
