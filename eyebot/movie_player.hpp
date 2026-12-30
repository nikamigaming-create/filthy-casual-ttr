#pragma once
#include "movie_writer.hpp"
#include <wrl/client.h>

namespace eyebot {
// Only the writer's fixed-size MP4s are eligible. The decoder never calls
// into the engine and has just one pending frame, even on a slow headset.
class MoviePlayer {
    std::thread worker;
    std::atomic<bool> stopRequested{false};
    std::mutex guard;
    std::condition_variable wake;
    std::filesystem::path source;
    native_snapshot::Pixels pending{};
    unsigned published=0, displayed=0;

    void decode() {
        using Microsoft::WRL::ComPtr;
        ComPtr<IMFAttributes> options;
        ComPtr<IMFSourceReader> reader;
        ComPtr<IMFMediaType> type,actual;
        constexpr DWORD video=static_cast<DWORD>(MF_SOURCE_READER_FIRST_VIDEO_STREAM);
        if(FAILED(MFCreateAttributes(&options,1)) ||
           FAILED(options->SetUINT32(MF_SOURCE_READER_ENABLE_VIDEO_PROCESSING,TRUE)) ||
           FAILED(MFCreateSourceReaderFromURL(source.c_str(), options.Get(),&reader)) ||
           FAILED(reader->SetStreamSelection(static_cast<DWORD>(MF_SOURCE_READER_ALL_STREAMS),FALSE)) ||
           FAILED(reader->SetStreamSelection(video,TRUE)) ||
           FAILED(MFCreateMediaType(&type)) ||
           FAILED(type->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Video)) ||
           FAILED(type->SetGUID(MF_MT_SUBTYPE,MFVideoFormat_RGB32)) ||
           FAILED(reader->SetCurrentMediaType(video,nullptr,type.Get())) ||
           FAILED(reader->GetCurrentMediaType(video,&actual)))return;
        UINT32 w=0,h=0,stride=0;
        if(FAILED(MFGetAttributeSize(actual.Get(),MF_MT_FRAME_SIZE,&w,&h)) ||
           w!=MovieWriter::Width||h!=MovieWriter::Height)return;
        if(FAILED(actual->GetUINT32(MF_MT_DEFAULT_STRIDE,&stride)))stride=UINT32(-LONG(w*4));
        if(LONG(stride)!=LONG(w*4)&&LONG(stride)!=-LONG(w*4))return;
        using Clock=std::chrono::steady_clock;
        auto frameTime=Clock::now();
        while(!stopRequested){
            ComPtr<IMFSample> sample;
            DWORD flags=0;
            if(FAILED(reader->ReadSample(video,0,nullptr,&flags,nullptr,&sample))||
               (flags&(MF_SOURCE_READERF_ERROR|MF_SOURCE_READERF_CURRENTMEDIATYPECHANGED)))return;
            if(flags&MF_SOURCE_READERF_ENDOFSTREAM)return;
            if(!sample)continue;
            ComPtr<IMFMediaBuffer> buffer;
            if(FAILED(sample->ConvertToContiguousBuffer(&buffer)))return;
            BYTE* bytes=nullptr;DWORD length=0;
            if(FAILED(buffer->Lock(&bytes,nullptr,&length)))return;
            if(length!=w*h*4){buffer->Unlock();return;}
            {
                std::unique_lock<std::mutex> lock(guard);
                wake.wait_until(lock,frameTime,[&]{return stopRequested.load();});
                if(!stopRequested){
                    for(unsigned y=0;y<256;y++){
                        const auto row=bytes+(LONG(stride)<0?h-1-2*y:2*y)*w*4;
                        for(unsigned x=0;x<256;x++){
                            auto p=pending.data()+4*(y*256+x);
                            memcpy(p,row+8*x,3);p[3]=255;
                        }
                    }
                    ++published;
                }
            }
            buffer->Unlock();
            frameTime=std::max(frameTime,Clock::now())+std::chrono::microseconds(1000000/MovieWriter::FramesPerSecond);
        }
    }
public:
    ~MoviePlayer(){stop();}
    void stop(){
        // Both the wrist and full menu can request a stop on every tick.
        // No decoder means no waiter and no published frame to discard.
        if(!worker.joinable()&&source.empty())return;
        stopRequested=true;wake.notify_all();
        if(worker.joinable())worker.join();
        source.clear();published=displayed=0;
    }
    void play(const std::filesystem::path& path){
        if(source==path)return;
        stop();
        if(path.empty())return;
        source=path;stopRequested=false;
        try{worker=std::thread([this]{
            if(FAILED(CoInitializeEx(nullptr,COINIT_MULTITHREADED)))return;
            if(SUCCEEDED(MFStartup(MF_VERSION))){
                decode();
                MFShutdown();
            }
            CoUninitialize();
        });}catch(...){source.clear();}
    }
    unsigned receive(native_snapshot::Pixels& out){
        std::unique_lock<std::mutex> lock(guard,std::try_to_lock);
        if(!lock||displayed==published)return 0;
        out=pending;return displayed=published;
    }
};
}
