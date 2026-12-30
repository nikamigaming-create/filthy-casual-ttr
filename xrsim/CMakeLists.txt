cmake_minimum_required(VERSION 3.21)
project(SeatedControlsSimulator LANGUAGES CXX)
if(NOT WIN32 OR NOT CMAKE_SIZEOF_VOID_P EQUAL 4)
    message(FATAL_ERROR "Requires Windows x86. Configure with -A Win32.")
endif()
add_library(bvr_xrsim32 SHARED
    xrsim_actions.cpp xrsim_compositor.cpp xrsim_control.cpp xrsim_frame.cpp
    xrsim_instance.cpp xrsim_log.cpp xrsim_session.cpp xrsim.def)
target_compile_features(bvr_xrsim32 PRIVATE cxx_std_17)
target_compile_definitions(bvr_xrsim32 PRIVATE NOMINMAX)
target_include_directories(bvr_xrsim32 PRIVATE ../third_party/openxr/include)
target_link_libraries(bvr_xrsim32 PRIVATE d3d11 dxgi d3dcompiler windowscodecs ole32 shell32 user32 advapi32)
