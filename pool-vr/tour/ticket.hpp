#pragma once
// No game memory in this contract. A local challenge is a single rack.
// A second (save-local) check in TourAward handles later legitimate rematches.
namespace fc_tour {
constexpr unsigned Saloon=0x107D7B;
constexpr unsigned Sunny=1, Pete=2, Chet=3;
constexpr unsigned SunnyRef=0x104E85,PeteRef=0x104C80,ChetRef=0x104C79;
struct Seat {
    unsigned generation=0, table=0, actor=0, number=0, mode=0, guest=0, rules=0;
    bool eligible() const {
        if(!generation||!table||!actor||!number||rules>2)return false;
        if(guest){
            return table==Saloon&&mode==4&&rules==1&&
                   ((guest==13&&number==Pete&&actor==PeteRef)||(guest==14&&number==Chet&&actor==ChetRef));
        }
        if(mode!=2||number==Pete||number==Chet)return false;
        if(number==Sunny)return table==Saloon&&actor==SunnyRef;
        return actor!=SunnyRef&&actor!=PeteRef&&actor!=ChetRef;
    }
    bool operator==(const Seat& b) const {
        return generation==b.generation&&table==b.table&&actor==b.actor&&number==b.number&&
               mode==b.mode&&guest==b.guest&&rules==b.rules;
    }
};
struct Ticket {
    Seat seat{};
    bool open=false;
    void start(Seat a){seat=a;open=a.eligible();}
    bool close(Seat a,bool finished,unsigned winner,unsigned shots,bool abandoned){
        const bool won=open&&seat==a&&finished&&winner==0&&shots>0&&!abandoned;
        open=false;
        return won;
    }
};
}
