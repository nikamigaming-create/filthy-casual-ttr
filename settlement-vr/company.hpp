// The device presents rows. Native scripts own faction decisions and world changes.
Script* companyScript{};

bool companyAccess(int action, unsigned slot, unsigned offset, settlement_crew::Page& page) {
    using namespace settlement_crew;
    if (!companyScript) return false;
    page = {};
    auto query = [&](int operation, unsigned first, unsigned second = 0) {
        Element result{};
        scripts->call(companyScript, nullptr, nullptr, &result, 3, operation, first, second);
        return result;
    };
    auto copyText = [&](char* destination, size_t size, int op, unsigned first) {
        auto result = query(op, first);
        if (result.type != 3 || !result.value.string) return false;
        strncpy_s(destination, size, result.value.string, _TRUNCATE);
        release(result);
        return true;
    };
    if (action == ReadPolicy || action == TogglePolicy) {
        auto result = query(action == ReadPolicy ? 5 : 6, 0);
        if (result.type != 1) return false;
        strcpy_s(page.note, result.value.number ? "Allow rivals" : "Separate enemies");
        return true;
    }
    const unsigned region=action==MojaveDirectory?1:action==CapitalDirectory?2:0;
    const auto size = query(0, 0, region);
    if (size.type != 1 || size.value.number <= 0) return false;
    page.total = static_cast<unsigned>(size.value.number);
    if (action == Directory || region) {
        if(offset>=page.total)return false;
        page.total=slot?std::min(slot,page.total-offset):page.total-offset;
        const unsigned width=directoryWidth(page.total),end=offset+page.total;
        for (unsigned i = offset; i < end; i+=width) {
            auto& row = page.rows[page.count++];
            auto entry=[&](unsigned index,unsigned& id){
                if(!region){id=index;return true;}
                auto item=query(8,index,region);
                if(item.type!=1||item.value.number<0)return false;
                id=static_cast<unsigned>(item.value.number);return true;
            };
            unsigned id{};
            if(!entry(i,id)||!copyText(row.name,sizeof(row.name),1,id))return false;
            row.id=width>1?i:id;
            if(width>1){
                char last[64]{};
                if(!entry(std::min(end,i+width)-1,id)||!copyText(last,sizeof(last),1,id))return false;
                char caption[64]{};
                sprintf_s(caption,"%.20s .. %.20s",row.name,last);
                strcpy_s(row.name,caption);
            }
        }
        strcpy_s(page.note,width>1?"Choose an alphabetical range.":"Select a faction.");
        return true;
    }
    if (slot >= page.total) return false;
    if (action == InspectFaction) {
        return copyText(page.rows[0].name, sizeof(page.rows[0].name), 1, slot)
            && copyText(page.rows[0].role, sizeof(page.rows[0].role), 2, slot)
            && copyText(page.note, sizeof(page.note), 3, slot);
    }
    if (action == RecruitFaction) return copyText(page.note, sizeof(page.note), 4, slot);
    if (action == CompareFactions && offset < page.total) {
        const auto reaction = query(7, slot, offset);
        if (reaction.type != 1 || reaction.value.number < 0 || reaction.value.number >= 16) return false;
        static const char* const types[]{"Neutral","Enemy","Ally","Friend"};
        const auto value = static_cast<unsigned>(reaction.value.number);
        strcpy_s(page.rows[0].role, types[value / 4]);
        strcpy_s(page.rows[1].role, types[value % 4]);
        return true;
    }
    return false;
}
