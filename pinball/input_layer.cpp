// Lets the pinball table see the triggers and buttons of a headset before the game does.
// It is only needed without the Filthy Casuals kit, which asks the table's plugin by itself.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "../interaction_provider.hpp"
#include "../third_party/openxr/include/openxr/openxr.h"
#include "../third_party/openxr/include/openxr/openxr_loader_negotiation.h"
#include <cstring>
#include <mutex>
#include <string>
#include <unordered_map>

namespace {
constexpr char LayerName[] = "XR_APILAYER_FILTHY_pinball";

XrInstance instance = XR_NULL_HANDLE;
PFN_xrGetInstanceProcAddr nextFunction = nullptr;
PFN_xrPathToString pathToString = nullptr;
PFN_xrCreateAction createAction = nullptr;
PFN_xrDestroyAction destroyAction = nullptr;
PFN_xrGetActionStateBoolean readButton = nullptr;
PFN_xrGetActionStateFloat readTrigger = nullptr;
PFN_xrDestroyInstance destroyInstance = nullptr;

std::mutex lock;
std::unordered_map<XrAction, std::string> actionNames;

int handOf(XrPath path) {
    char text[XR_MAX_PATH_LENGTH]{};
    uint32_t length = 0;
    if (path == XR_NULL_PATH || !pathToString || XR_FAILED(pathToString(instance, path, sizeof text, &length, text))) return -1;
    return !strcmp(text, "/user/hand/left") ? 0 : !strcmp(text, "/user/hand/right") ? 1 : -1;
}

// True when the table keeps this button for itself.
bool keeps(const XrActionStateGetInfo& asked, bool working, float value) {
    if (GetModuleHandleW(L"SeatedInput.dll")) return false;
    const HMODULE plugin = GetModuleHandleW(L"FCPinball.dll");
    const auto query = plugin ? reinterpret_cast<fc_interaction::Query>(GetProcAddress(plugin, "FC_InteractionProviderV1")) : nullptr;
    const int hand = query ? handOf(asked.subactionPath) : -1;
    if (hand < 0) return false;
    std::string name;
    {
        const std::lock_guard<std::mutex> guard(lock);
        const auto found = actionNames.find(asked.action);
        if (found == actionNames.end()) return false;
        name = found->second;
    }
    return query()->input(name.c_str(), hand, working ? 8 : 0, working ? value : 0, 0) == 1;
}

XrResult XRAPI_CALL onCreateAction(XrActionSet set, const XrActionCreateInfo* info, XrAction* action) {
    const XrResult result = createAction(set, info, action);
    if (XR_SUCCEEDED(result)) {
        const std::lock_guard<std::mutex> guard(lock);
        actionNames[*action] = info->actionName;
    }
    return result;
}
XrResult XRAPI_CALL onDestroyAction(XrAction action) {
    const XrResult result = destroyAction(action);
    if (XR_SUCCEEDED(result)) {
        const std::lock_guard<std::mutex> guard(lock);
        actionNames.erase(action);
    }
    return result;
}
XrResult XRAPI_CALL onReadButton(XrSession session, const XrActionStateGetInfo* asked, XrActionStateBoolean* state) {
    const XrResult result = readButton(session, asked, state);
    if (XR_SUCCEEDED(result) && keeps(*asked, state->isActive, state->currentState ? 1.f : 0.f)) state->currentState = state->changedSinceLastSync = XR_FALSE;
    return result;
}
XrResult XRAPI_CALL onReadTrigger(XrSession session, const XrActionStateGetInfo* asked, XrActionStateFloat* state) {
    const XrResult result = readTrigger(session, asked, state);
    if (XR_SUCCEEDED(result) && keeps(*asked, state->isActive, state->currentState)) state->currentState = 0, state->changedSinceLastSync = XR_FALSE;
    return result;
}
XrResult XRAPI_CALL onDestroyInstance(XrInstance ended) {
    const XrResult result = destroyInstance(ended);
    const std::lock_guard<std::mutex> guard(lock);
    actionNames.clear();
    instance = XR_NULL_HANDLE;
    return result;
}

template <class Function>
void wrap(const char* asked, const char* name, Function& next, Function ours, PFN_xrVoidFunction* function) {
    if (strcmp(asked, name)) return;
    next = reinterpret_cast<Function>(*function);
    *function = reinterpret_cast<PFN_xrVoidFunction>(ours);
}

XrResult XRAPI_CALL getFunction(XrInstance from, const char* name, PFN_xrVoidFunction* function) {
    if (!name || !function) return XR_ERROR_VALIDATION_FAILURE;
    if (!strcmp(name, "xrGetInstanceProcAddr")) {
        *function = reinterpret_cast<PFN_xrVoidFunction>(getFunction);
        return XR_SUCCESS;
    }
    if (!nextFunction) return XR_ERROR_INITIALIZATION_FAILED;
    const XrResult result = nextFunction(from, name, function);
    if (XR_FAILED(result)) return result;
    wrap(name, "xrCreateAction", createAction, &onCreateAction, function);
    wrap(name, "xrDestroyAction", destroyAction, &onDestroyAction, function);
    wrap(name, "xrGetActionStateBoolean", readButton, &onReadButton, function);
    wrap(name, "xrGetActionStateFloat", readTrigger, &onReadTrigger, function);
    wrap(name, "xrDestroyInstance", destroyInstance, &onDestroyInstance, function);
    return result;
}

XrResult XRAPI_CALL createInstance(const XrInstanceCreateInfo* info, const XrApiLayerCreateInfo* layer, XrInstance* made) {
    if (!layer || !layer->nextInfo || !made) return XR_ERROR_INITIALIZATION_FAILED;
    const auto* const next = layer->nextInfo;
    XrApiLayerCreateInfo rest = *layer;
    rest.nextInfo = next->next;
    nextFunction = next->nextGetInstanceProcAddr;
    const XrResult result = next->nextCreateApiLayerInstance(info, &rest, made);
    if (XR_SUCCEEDED(result)) {
        instance = *made;
        nextFunction(*made, "xrPathToString", reinterpret_cast<PFN_xrVoidFunction*>(&pathToString));
    }
    return result;
}
}

extern "C" __declspec(dllexport) XrResult XRAPI_CALL xrNegotiateLoaderApiLayerInterface(const XrNegotiateLoaderInfo* loader, const char* name, XrNegotiateApiLayerRequest* request) {
    if (!loader || !name || strcmp(name, LayerName) || !request || loader->minInterfaceVersion > 1 || loader->maxInterfaceVersion < 1) return XR_ERROR_INITIALIZATION_FAILED;
    request->layerInterfaceVersion = 1;
    request->layerApiVersion = XR_MAKE_VERSION(1, 0, 0);
    request->getInstanceProcAddr = getFunction;
    request->createApiLayerInstance = createInstance;
    return XR_SUCCESS;
}
