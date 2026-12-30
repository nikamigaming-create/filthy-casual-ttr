#pragma once
#include "../nvse_function.hpp"
#include "../settings_ui.hpp"
#include "../build_adapter.hpp"
#include <algorithm>
#include <array>
#include <string>

namespace eyebot::blueprints {
// The item order in the free building preview is part of saved forts.
// The paid index is independent and alphabetical. Read only the two
// titles at the edges of each visible volume, never the entire catalog.
struct Shelves {
    static constexpr std::array<const char*,16> names{
        "Shelters","Street works","Boundaries","Structure","Furnishings",
        "Utilities","Trade and signs","Storage","Vaults","Casino",
        "Buildings","Landmarks","Architecture","Interior kits","Structures","Scenery"
    };
    static constexpr int perBook=128,perScreen=6;
    static_assert(perScreen+3<=fc_settings::MaxRows);
    Scripts* api{};
    Script* script{};
    int category=-1,offset=0,selected=0;
    std::string notice;
    enum Kind { Clear, Category, Volume, Prev, Next };
    struct Choice {Kind kind{}; int value{};};
    Choice choices[fc_settings::MaxRows]{};
    unsigned count{};

    void prepare(Scripts& scripts) {
        if(GetFileAttributesA("Data\\NVSE\\user_defined_functions\\FilthyCasual\\City\\Blueprints.txt")==INVALID_FILE_ATTRIBUTES)return;
        Element form{};
        auto check=scripts.expression("GetFormFromMod \"Filthy City Plans.esp\" \"000902\"");
        if(check&&scripts.call(check,nullptr,nullptr,&form,0)&&form.type==2&&form.value.form){
            api=&scripts;
            script=fc::nvse::loadFunction(scripts,"City/Blueprints");
        }
    }
    Element call(int op,int section=0,int book=0)const {
        Element ret{};
        if(script)api->call(script,nullptr,nullptr,&ret,3,op,section,book);
        return ret;
    }
    int number(int op,int section=0,int book=0)const {
        auto ret=call(op,section,book);
        return ret.type==1?int(ret.value.number):-1;
    }
    bool available() {
        selected=number(0);
        return selected>=0&&selected<4096;
    }
    std::string active()const {
        return selected?std::string(names[selected/256])+" "+std::to_string(selected%256):"OFF";
    }
    void start() {
        category=-1;
        offset=selected?selected/256/perScreen*perScreen:0;
        notice.clear();
    }
    bool back() {
        if(category<0)return false;
        offset=category/perScreen*perScreen;
        category=-1;
        notice.clear();
        return true;
    }
    std::string span(int book)const {
        auto result=call(2,category,book);
        if(result.type!=3||!result.value.string)return {};
        std::string text=result.value.string;
        build_adapter::freeGameString(result.value.string);
        auto bar=text.find('|');
        if(bar==std::string::npos)return {};
        auto clean=[](std::string s) {
            if(s.compare(0,7,"Plan - ")==0)s.erase(0,7);
            return s;
        };
        auto a=clean(text.substr(0,bar)),b=clean(text.substr(bar+1));
        auto kit=[](const std::string& s){return s.substr(0,s.find(" / "));};
        if(kit(a)==kit(b)){
            const auto pos=a.find(" / ");
            if(pos!=std::string::npos){
                a.erase(0,pos+3);
                b.erase(0,pos+3);
            }
        }else {a=kit(a);b=kit(b);}
        return a.substr(0,14)+" - "+b.substr(0,14);
    }
    void paint(fc_settings::View& view) {
        count=0;
        auto row=[&](Kind kind,int value,const std::string& label,const std::string& right){
            choices[count++]={kind,value};
            auto& r=view.rows[view.count++];
            strncpy_s(r.label,label.c_str(),_TRUNCATE);
            strncpy_s(r.value,right.c_str(),_TRUNCATE);
        };
        const int total=category<0?int(names.size()):(std::max(0,number(1,category))+perBook-1)/perBook;
        if(category<0){
            strcpy_s(view.title,"WORKBENCH PLANS");
            row(Clear,0,"Regular recipes only",selected?"RESET":"ON");
        }else _snprintf_s(view.title,_TRUNCATE,"PLANS / %s",names[category]);
        for(int i=offset;i<std::min(total,offset+perScreen);++i){
            if(category<0){
                int n=number(1,i);
                if(n>0)row(Category,i,names[i],selected&&selected/256==i?"ON":std::to_string(n));
            }else{
                std::string code=std::to_string(i+1);
                auto title=span(i+1);
                if(!title.empty())row(Volume,i+1,code+". "+title,selected==category*256+i+1?"ON":"USE");
            }
        }
        if(offset)row(Prev,0,"Previous page","OPEN");
        if(offset+perScreen<total)row(Next,0,"Next page","OPEN");
        if(notice.empty())
            _snprintf_s(view.note,_TRUNCATE,"Pick one volume to add its plans at workbenches. Current choice is %s.",active().c_str());
        else strncpy_s(view.note,notice.c_str(),_TRUNCATE);
    }
    bool choose(unsigned row) {
        if(row>=count)return false;
        auto c=choices[row];
        notice.clear();
        switch(c.kind) {
            case Prev:offset=std::max(0,offset-perScreen);return true;
            case Next:offset+=perScreen;return true;
            case Category:
                category=c.value;
                offset=selected/256==category&&selected%256?(selected%256-1)/perScreen*perScreen:0;
                return true;
            case Clear:
                if(number(4)==0){selected=0;notice="City plans are off at workbenches. Your blueprints and buildings are safe.";}
                else notice="Could not clear the selected volume.";
                return false;
            case Volume:
                if(number(3,category,c.value)==category*256+c.value){
                    selected=category*256+c.value;
                    notice="Use a workbench to craft "+active()+" plans with scrap metal. Regular recipes stay available.";
                }else notice="That volume is unavailable.";
                return false;
        }
        return false;
    }
};
}
