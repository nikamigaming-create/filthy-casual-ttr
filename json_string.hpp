#pragma once
#include <string>
#include <string_view>

namespace fc_json {
// std::quoted leaves control characters such as native menu line breaks
// unescaped. JSON strings must have no literal C0 bytes.
inline std::string jsonString(std::string_view value) {
    static constexpr char hex[]="0123456789abcdef";
    std::string out;
    out.reserve(value.size()+2);
    out.push_back('"');
    for(unsigned char c:value){
        if(c<32){
            out+="\\u00";
            out+=hex[c>>4];
            out+=hex[c&15];
        }else{
            if(c=='"'||c=='\\')out+='\\';
            out+=char(c);
        }
    }
    out.push_back('"');
    return out;
}
}
