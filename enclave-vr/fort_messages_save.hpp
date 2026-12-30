#pragma once
#include "fort_messages.hpp"
#include "../nvse_api.hpp"
#include <cmath>
#include <limits>

namespace fort_messages::save {
// xNVSE's public serialization interface through ResolveRefID (PluginAPI.h).
// JIP owns the co-save record; only the public load-order resolver is used here.
using Resolve=bool(__cdecl*)(unsigned,unsigned*);
struct Serialization {unsigned version;void* callbacksAndRecords[8];Resolve resolve;};
static_assert(offsetof(Serialization,resolve)==0x24);

inline Arrays* arrays{};
inline Serialization* serialization{};
inline Script *writeAux{},*readAux{},*sizeAux{};
inline bool ready(){return arrays&&serialization&&serialization->version>=2&&writeAux&&readAux&&sizeAux;}

inline Element number(unsigned n){Element e;e.type=1;e.value.number=n;return e;}
inline Element string(const std::string& s){Element e;e.type=3;e.value.string=const_cast<char*>(s.c_str());return e;}
inline std::vector<Element> encode(const Mailbox& box){
    std::vector<Element> out{number(1),number(unsigned(box.messages.size()))};
    for(const auto& m:box.messages){
        out.insert(out.end(),{number(m.script),number(m.object),number(m.interactive),string(m.body),number(unsigned(m.buttons.size()))});
        for(const auto& b:m.buttons)out.insert(out.end(),{number(b.original),string(b.label)});
    }
    out.push_back(number(unsigned(box.replies.size())));
    for(const auto& [key,choice]:box.replies)out.insert(out.end(),{number(key.first),number(key.second),number(choice)});
    return out;
}
struct Reader {
    const std::vector<Element>& data;
    size_t pos=0;
    bool valid=true;
    unsigned word(){
        if(pos>=data.size()||data[pos].type!=1){valid=false;return 0;}
        double n=data[pos++].value.number;
        if(!std::isfinite(n)||n<0||n>std::numeric_limits<unsigned>::max()||n!=std::floor(n)){valid=false;return 0;}
        return unsigned(n);
    }
    std::string text(){
        if(pos>=data.size()||data[pos].type!=3||!data[pos].value.string){valid=false;return {};}
        return data[pos++].value.string;
    }
};
inline bool decode(const std::vector<Element>& data,Resolve remap,Mailbox& result){
    Reader in{data};
    if(in.word()!=1)return false;
    Mailbox restored;
    const auto owner=[&](unsigned& id){return !id||remap(id,&id);};
    auto count=in.word();
    if(count>64)return false;
    for(unsigned i=0;i<count&&in.valid;++i){
        Message m;m.script=in.word();m.object=in.word();
        const bool installed=owner(m.script)&&owner(m.object);
        m.interactive=in.word()!=0;m.body=in.text();auto buttons=in.word();
        if(m.body.size()>16383||!buttons||buttons>16)return false;
        for(unsigned j=0;j<buttons;++j){
            auto choice=in.word();auto label=in.text();
            if(choice>=32||label.size()>16383)return false;
            m.buttons.push_back({int(choice),std::move(label)});
        }
        if(installed&&in.valid&&!restored.push(std::move(m)))return false;
    }
    count=in.word();
    if(count>(data.size()-in.pos)/3)return false;
    for(unsigned i=0;i<count&&in.valid;++i){
        auto script=in.word(),object=in.word(),choice=in.word();
        if(choice>=32)return false;
        if(owner(script)&&owner(object))restored.replies[{script,object}]=int(choice);
    }
    if(!in.valid||in.pos!=data.size())return false;
    result=std::move(restored);return true;
}
inline void prepare(Scripts& scripts){
    if(!arrays||!serialization)return;
    writeAux=scripts.compile("array_var records\nbegin function {records}\nSetFunctionValue (player.AuxVarSetFromArr \"_FC.ModMessages.v1\" records)\nend");
    readAux=scripts.expression("player.AuxVarGetAsArr \"_FC.ModMessages.v1\"");
    sizeAux=scripts.expression("player.AuxVarSize \"_FC.ModMessages.v1\"");
}
inline bool store(Scripts& scripts,const Mailbox& box){
    if(box.messages.empty()&&box.replies.empty()){
        Element saved;
        if(scripts.call(sizeAux,nullptr,nullptr,&saved,0)&&saved.type==1&&saved.value.number<=0)return true;
    }
    const auto values=encode(box);
    using Create=void*(__cdecl*)(const Element*,unsigned,Script*);
    void* array=reinterpret_cast<Create>(arrays->createArray)(values.data(),unsigned(values.size()),writeAux);
    Element count;
    return array&&scripts.call(writeAux,nullptr,nullptr,&count,1,array)&&count.type==1&&count.value.number==values.size();
}
template<class Release> bool restore(Scripts& scripts,Mailbox& box,Release release){
    Element saved;
    if(!scripts.call(sizeAux,nullptr,nullptr,&saved,0)||saved.type!=1)return false;
    if(saved.value.number<=0)return true; // Earlier saves have no inbox.
    Element arr;
    if(!scripts.call(readAux,nullptr,nullptr,&arr,0)||arr.type!=4||!arr.value.array)return false;
    const auto size=arrays->size(arr.value.array);
    if(!size)return true;
    if(size>65535)return false;
    std::vector<Element> entries(size);
    bool ok=arrays->elements(arr.value.array,entries.data(),nullptr)&&decode(entries,serialization->resolve,box);
    for(auto& e:entries)if(e.type==3&&e.value.string)release(e.value.string);
    return ok;
}
}
