#pragma once
namespace sunny_rules {
constexpr float jitter(unsigned shot,unsigned generation){
 return (int((shot*2654435761u+generation*40503u)%2001u)-1000)/1000.f;
}
// A fixed angle can miss a distant cut by several units at contact.
// Limit lateral error as a fraction of the 12-unit radius, per tier.
constexpr float aimLimit(int skill,float distance){
 const float radians=(skill==2?.05f:skill==1?.28f:1.8f)*.01745329252f;
 const float offset=skill==2?.09f:skill==1?.45f:3.f;
 return distance*radians>offset?offset/distance:radians;
}
constexpr bool target(int rules,int ball,int lowest,int group){
 if(rules==1)return ball>=1&&ball<=9&&ball==lowest;
 if(rules!=0||ball==8||ball<1||ball>15)return false;
 return !group||group==(ball<8?1:2);
}
}
