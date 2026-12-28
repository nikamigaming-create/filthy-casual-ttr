#pragma once
// Opt-in, sparse XR_EXT_hand_tracking data. Only the explicitly positioned
// index tip is valid. A controller does not imply a tracked finger.
namespace xrsim::index_fixture {
inline bool available(){
    char v[4]{};
    return GetEnvironmentVariableA("FC_XRSIM_INDEX_TEST",v,4)==1 && v[0]=='1';
}
inline bool enabled=false;
struct Tracker {XrSession session=XR_NULL_HANDLE;XrHandTrackerEXT token=XR_NULL_HANDLE;int hand=0;};
inline std::mutex mutex;
inline Tracker slots[8];
inline uint32_t generation=0;

inline XrResult XRAPI_CALL create(XrSession session,const XrHandTrackerCreateInfoEXT* info,XrHandTrackerEXT* out){
    if(!enabled||!session_valid(session))return XR_ERROR_HANDLE_INVALID;
    if(!info||!out||info->type!=XR_TYPE_HAND_TRACKER_CREATE_INFO_EXT||
       (info->hand!=XR_HAND_LEFT_EXT&&info->hand!=XR_HAND_RIGHT_EXT)||
       info->handJointSet!=XR_HAND_JOINT_SET_DEFAULT_EXT)return XR_ERROR_VALIDATION_FAILURE;
    std::lock_guard<std::mutex> lock(mutex);
    for(uint32_t i=0;i<8;++i){
        if(slots[i].session==session)continue;
        *out=make_handle(HT_HAND_TRACKER,i,++generation);
        slots[i]={session,*out,info->hand==XR_HAND_LEFT_EXT?0:1};
        return XR_SUCCESS;
    }
    return XR_ERROR_LIMIT_REACHED;
}
inline XrResult XRAPI_CALL destroy(XrHandTrackerEXT token){
    std::lock_guard<std::mutex> lock(mutex);
    for(auto& slot:slots)if(token&&slot.token==token){slot={};return XR_SUCCESS;}
    return XR_ERROR_HANDLE_INVALID;
}
inline XrResult XRAPI_CALL locate(XrHandTrackerEXT token,const XrHandJointsLocateInfoEXT* info,
        XrHandJointLocationsEXT* out){
    if(!info||!out||info->type!=XR_TYPE_HAND_JOINTS_LOCATE_INFO_EXT||out->type!=XR_TYPE_HAND_JOINT_LOCATIONS_EXT||
       !out->jointLocations||out->jointCount!=XR_HAND_JOINT_COUNT_EXT)return XR_ERROR_VALIDATION_FAILURE;
    if(info->time<=0)return XR_ERROR_TIME_INVALID;
    Tracker tracker{};
    {
        std::lock_guard<std::mutex> lock(mutex);
        for(const auto& slot:slots)if(slot.token==token)tracker=slot;
    }
    if(!token||!session_valid(tracker.session))return XR_ERROR_HANDLE_INVALID;
    auto* base=space_get(info->baseSpace);
    if(!base)return XR_ERROR_HANDLE_INVALID;
    for(uint32_t j=0;j<out->jointCount;++j)out->jointLocations[j]={};
    for(auto* n=static_cast<XrBaseOutStructure*>(out->next);n;n=n->next){
        if(n->type!=XR_TYPE_HAND_JOINT_VELOCITIES_EXT)continue;
        auto* v=reinterpret_cast<XrHandJointVelocitiesEXT*>(n);
        if(!v->jointVelocities||v->jointCount!=out->jointCount)return XR_ERROR_VALIDATION_FAILURE;
        for(uint32_t j=0;j<v->jointCount;++j)v->jointVelocities[j]={};
    }
    FrameSnapshot frame{};
    snapshot_copy(frame);
    out->isActive=XR_FALSE;
    int h=tracker.hand;
    if(!frame.rig.indexValid[h]||!frame.rig.handValid[h]||frame.state!=XR_SESSION_STATE_FOCUSED)return XR_SUCCESS;
    Pose anchor;
    bool tracked=false;
    if(!space_pose(*base,frame,anchor,tracked)||!tracked)return XR_SUCCESS;
    Pose p=pose_identity();p.p=frame.rig.indexInAim[h];
    auto& tip=out->jointLocations[XR_HAND_JOINT_INDEX_TIP_EXT];
    tip.pose=to_xr(pose_mul(pose_inverse(anchor),pose_mul(frame.aimWorld[h],p)));
    tip.radius=.008f;
    tip.locationFlags=XR_SPACE_LOCATION_POSITION_VALID_BIT|XR_SPACE_LOCATION_POSITION_TRACKED_BIT;
    out->isActive=XR_TRUE;
    return XR_SUCCESS;
}
} // namespace xrsim::index_fixture
