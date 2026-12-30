#pragma once
#include <string>
#include <string_view>

namespace eyebot {
// The native radio owns the choice indices and formats its own counts.
// Its unformatted title can end in a second line with the value missing.
inline std::string commandNote(std::string_view body) {
    std::string result;
    while (!body.empty()) {
        auto end = body.find_first_of("\r\n");
        auto line = body.substr(0, end);
        auto start = line.find_first_not_of(" \t");
        if (start != line.npos) {
            line = line.substr(start, line.find_last_not_of(" \t") - start + 1);
            if (line.back() != ':' && line.find('%') == line.npos) {
                if (!result.empty()) result += "  ";
                result += line;
            }
        }
        if (end == body.npos) break;
        body.remove_prefix(end + 1);
    }
    return result.empty() ? "Choose a radio command." : result;
}
}
