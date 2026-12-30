#pragma once
#include "planner.hpp"
#include "cue.hpp"
#include <limits>
namespace nine {
using poolplan::V;
using poolplan::Table;
struct Plan {
    V direction{};
    double pace=0, score=-1e9;
    int first=-1,pocket=-1;
    bool valid()const{return pace>0;}
};
inline double reach(V from,V axis){
    return poolcue::stanceDistance(float(from.x),float(from.y),float(axis.x),float(axis.y));
}
inline V rotate(V a,double r){
    return {a.x*std::cos(r)-a.y*std::sin(r),a.x*std::sin(r)+a.y*std::cos(r)};
}
inline V unit(V a){return a*(1./std::max(.001,poolplan::length(a)));}
inline V pocket(int k){return {504.*(k%3),k<3?-10.:502.};}
inline Plan decide(const Table& table,int low,int shots,int seat=0,int skill=1){
    Plan best;
    if(low<1||low>9||!table[0].live||!table[low].live)return best;
    auto q=table[0].p, obj=table[low].p;
    auto line=obj-q;
    if(shots==0){
        // A full break with a small cut. The physics engine decides what drops.
        return {rotate(unit(line),seat?.009:-.009),1455.,1.,low,-1};
    }
    auto tryLine=[&](V d,double speed){
        if(poolplan::length(d)<.00001)return;
        d=unit(d);
        double stretch=reach(q,d);
        if(stretch>167)return;
        Table test=table;
        test[0].v=d*speed;
        poolplan::Result trial;
        trial.pockets.fill(-1);
        for(int i=0;i<1200;i++){
            bool rolling=poolplan::step(test,1./120.,&trial);
            if(trial.firstHit>0&&trial.firstHit!=low)return;
            if(!test[0].live)return;
            if(!rolling)break;
        }
        if(trial.firstHit!=low)return;
        int down=0;
        double leave=0;
        for(int b=1;b<=9;b++){
            if(trial.pockets[b]>=6)return;
            if(trial.pockets[b]>=0)++down;
            if(test[b].live&&!leave)leave=poolplan::length(test[b].p-test[0].p);
        }
        double score=1000.*down+5000.*(!test[9].live)+200.*(!test[low].live)
                   -trial.banksBeforeHit*11-stretch*.16-trial.banks*3-std::abs(speed-705.)*.015;
        if(down)score-=std::abs(leave-218.)*.028;
        else score+=leave*.04;
        if(score>best.score)best={d,speed,score,trial.firstHit,trial.pockets[low]};
    };
    for(int k=0;k<6;k++){
        auto ghost=obj-unit(pocket(k)-obj)*24.;
        if(poolplan::dot(unit(ghost-q),unit(obj-ghost))<.08)continue;
        double tolerance=1./std::max(30.,poolplan::length(ghost-q));
        for(double shift:{0.,-.7,.7,-1.4,1.4,-2.7,2.7})
            for(double speed:{510.,650.,805.,960.})tryLine(rotate(ghost-q,tolerance*shift),speed);
    }
    if(best.score<300.){
        // Include one-rail kicks and banks. The search only reads a copy.
        auto bank=poolplan::planTarget(table,low,780.);
        if(bank.valid)tryLine(bank.direction,bank.speed);
        for(int i=-8;i<=8;i++){
            auto d=rotate(line,i*2.5/std::max(25.,poolplan::length(line)));
            for(double speed:{550.,765.,950.})tryLine(d,speed);
        }
    }
    if(!best.valid()){
        // Leave a genuine attempted shot if snookered. The normal referee
        // still judges fouls and the incoming shooter receives ball in hand.
        auto d=unit(line);
        if(reach(q,d)>167.){
            double minReach=1e6;
            for(V dir:{V{1,0},V{-1,0},V{0,1},V{0,-1}})if(reach(q,dir)<minReach){d=dir;minReach=reach(q,d);}
        }
        best={d,725.,-1e8,-1,-1};
    }
    double noise=std::sin(29.17*shots+20.208*seat+obj.y*.27);
    double error=std::array<double,3>{2.65,.68,.19}[std::clamp(skill,0,2)];
    best.direction=rotate(best.direction,error*noise/std::max(80.,poolplan::length(line)));
    return best;
}
inline V spot(const Table& table,int low){
    if(low<1||low>9||!table[low].live)return {250,250};
    V target=table[low].p,choice{250,250};
    double best=-1e9;
    for(int k=0;k<6;k++){
        V axis=unit(pocket(k)-target);
        for(double gap:{130.,200.,275.,82.,47.}){
            auto q=target-axis*gap;
            if(q.x<26||q.x>974||q.y<26||q.y>474||reach(q,axis)>155.)continue;
            double score=-poolplan::length(target-pocket(k))-std::abs(gap-160)*.12;
            for(int b=1;b<=9;b++)if(b!=low&&table[b].live){
                V v=table[b].p-q;
                double t=std::clamp(poolplan::dot(v,axis),0.,poolplan::length(q-pocket(k)));
                if(poolplan::length(v-axis*t)<26.)score-=2000.;
                if(poolplan::length(v)<26)score-=1e6;
            }
            if(score>best){choice=q;best=score;}
        }
    }
    return choice;
}
}
