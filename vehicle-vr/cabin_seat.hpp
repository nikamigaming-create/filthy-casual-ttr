// Game thread owns the reference and saved position. Only the input gate and
// the HUD text cross threads. One exact integer in the reference's NVSE save.
namespace cabin_seat {
struct Position {
 int x=0,y=0,z=0;
 int pack()const{return 1+x+5+11*(y+4+12*(z+12));}
 static Position unpack(int n){
  if(n<1||n>3300)return {};
  --n;return {n%11-5,n/11%12-4,n/132-12};
 }
 scene::Vec units()const{return {x*.7f,y*.7f,z*.7f};}
};
Position saved{},current{};
Script *readSeat{},*storeSeat{};
unsigned ref=0;
std::atomic<bool> editing{},offer{};
std::mutex hudLock;
std::string hud,label;
bool pending=false,armed=false,wasX=false;
ULONGLONG until=0,nextStep=0,lastReport=0;
void display(std::string text){std::lock_guard<std::mutex> g(hudLock);hud=text;}
void clear(){
 if(!ref)return;
 ref=0;current=saved={};editing=false;offer=false;pending=armed=wasX=false;until=nextStep=0;display("");
}
void init(){
 readSeat=compile("ref vehicle\nbegin function {vehicle}\nSetFunctionValue (vehicle.AuxVarGetFlt \"_FCSeatXYZ1\")\nend");
 storeSeat=compile("ref vehicle\nint packed\nbegin function {vehicle packed}\nvehicle.AuxVarSetFlt \"_FCSeatXYZ1\" packed\nSetFunctionValue (vehicle.AuxVarGetFlt \"_FCSeatXYZ1\")\nend");
}
void board(const char* name){
 clear();if(!readSeat||!storeSeat)return;
 auto result=call(readSeat,car);
 if(result.type!=1)return;
 ref=car->id;label=name;wasX=true;
 double n=result.value.number;
 bool known=n>=1&&n<=3300&&std::floor(n)==n;
 saved=current=Position::unpack(known?int(n):0);
 offer=!known;until=GetTickCount64()+(known?2000:10000);
 display(label+(known?"  /  Seat restored":"  /  Adjust your seat?\nX  Adjust     Drive to keep default"));
}
void finish(bool save){
 if(save){
  auto result=call(storeSeat,car,current.pack());
  if(result.type!=1||result.value.number!=current.pack()){
   display("Seat save failed\nA  Retry     B  Cancel");armed=false;return;
  }
  saved=current;
 }else current=saved;
 display(label+(save?"  /  Seat saved":"  /  Seat unchanged"));
 until=GetTickCount64()+1800;
 {std::lock_guard<std::mutex> g(lock);
  for(auto& h:hands){h.b=h.x=h.stick=h.triggerClaim=h.gripClaim=false;h.sx=h.sy=h.grip=h.trigger=0;h.rimPressAt=0;}
  editing=false;
 }
}
void tick(){
 if(!ref||!car||car->id!=ref)return;
 auto now=GetTickCount64();
 Hand l,r;{std::lock_guard<std::mutex> g(lock);l=hands[0];r=hands[1];}
 bool live=!nativeMenu&&l.valid&&r.valid&&now-l.poseAt<450&&now-r.poseAt<450;
 if(!testDir.empty()&&now>=lastReport){
  lastReport=now+100;
  std::ofstream(testDir+"\\seat.json")<<"{\"ref\":"<<ref<<",\"editing\":"<<editing.load()<<",\"offer\":"<<offer.load()<<",\"saved\":"<<saved.pack()<<",\"cm\":["<<current.x<<","<<current.y<<","<<current.z<<"]}";
 }
 if(!editing&&until&&now>=until&&live){if(offer)call(storeSeat,car,saved.pack());offer=false;until=0;display("");}
 if(!live){if(offer)until=now+10000;armed=false;wasX=true;return;}
 if(offer&&(l.trigger>.15f||r.trigger>.15f||std::abs(l.sy)>.25f||std::abs(l.sx)>.25f||l.grip>.65f||r.grip>.65f)){
  offer=false;call(storeSeat,car,saved.pack());display("");
 }
 if(pending||(offer&&l.x&&!wasX)){
  pending=false;offer=false;editing=true;armed=false;nextStep=0;resetGrips();
 }
 wasX=l.x;
 if(!editing)return;
 if(!armed){
  if(l.x||r.x||r.b||std::abs(l.sx)>.2f||std::abs(l.sy)>.2f||std::abs(r.sy)>.2f){
   display("Release buttons and center sticks");return;
  }
  armed=true;
 }
 if(r.b||r.x){finish(!r.b);return;}
 auto step=[](float a){return a>.35f?1:a<-.35f?-1:0;};
 int dx=step(l.sx),dy=step(l.sy),dz=step(r.sy);
 if(l.x){current={};nextStep=now+320;}
 else if(!dx&&!dy&&!dz)nextStep=0;
 else if(now>=nextStep){
  current.x=std::clamp(current.x+dx,-5,5);
  current.y=std::clamp(current.y+dy,-4,7);
  current.z=std::clamp(current.z+dz,-12,12);
  nextStep=now+(nextStep?125:320);
 }
 char s[200];sprintf_s(s,"%s   /   Seat   (cm)\nL  Side %+d  Forward %+d   R  Height %+d\nA  Save     X  Reset     B  Cancel",label.c_str(),current.x,current.y,current.z);
 display(s);
}
}
