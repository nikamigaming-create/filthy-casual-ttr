void* boardRoot(unsigned id){
 if(!id)return nullptr;
 auto r=physical_reload_adapter::lookup(id);return r?scene::root(r):nullptr;
}
void paintRange(){
 unsigned mask=0;
 for(int j=0;j<4;++j){
  auto root=boardRoot(boards[j]);if(!root)continue;
  auto board=find(root,"FCA_Slider");if(!board)continue;
  mask|=1<<j;
  if(j==3)local(board).p.x=face(j,seconds).x-targets[j].face.x;
  auto flag=find(board,"FCA_Flag");
  bool ring=flags[j]>seconds;
  bool adjust=dirty||!(available&(1<<j))||adapter::visible(flag)!=ring;
  show(flag,ring);
  if(adjust)for(int k=0;k<6;++k){
   auto& hit=series.pins[k];
   for(int b=0;b<2;++b){
    char key[32];sprintf_s(key,"FCA_%s%d",b?"Bolt":"Arrow",k);
    auto m=find(board,key);if(!m)continue;
    bool visible=k<series.count&&hit.lane==j&&int(hit.bolt)==b;
    show(m,visible);
    if(visible){
     auto p=hit.offset-Y*6.f-hit.direction*(gear[b].length-4.1f);
     local(m)=look(p,hit.direction,hit.up);
    }
   }
  }
  if(adjust||j==3)scene::update(board);
 }
 static void* lastPanel=nullptr;
 auto root=boardRoot(panel);
 if(root&&(dirty||lastPanel!=root)){
  int values[]={series.count,series.last,series.total,series.best};
  for(int j=0;j<8;++j){
   auto maskDigit=digits[(values[j/2]/(j%2?1:10))%10];
   for(int k=0;k<7;++k){
    char key[20];sprintf_s(key,"FCA_D%d%d",j,k);
    show(find(root,key),(maskDigit&(1<<k))!=0);
   }
  }
  scene::update(root);
 }
 lastPanel=root;available=mask;dirty=false;
}
Transform relative(Transform from,Transform t){
 return basis(scene::inverseRotate(from,t.p-from.p),scene::inverseRotate(from,rotate(t,X)),
  scene::inverseRotate(from,rotate(t,Y)),scene::inverseRotate(from,rotate(t,Z)),t.scale/from.scale);
}
void pose(void* rigRoot,const Rig& r,int a,const Transform& hip,bool showAmmo,bool showArc){
 if(r.index<0||!rigRoot)return;
 auto& w=gear[r.index];
 for(int side=0;side<2;++side){
  Arm solution;solution.solve(w,side?1.f:-1.f,r.string);
  for(int k=0;k<w.n-1;k++){
   char key[18];sprintf_s(key,"FCA_%c%d",side?'R':'L',k);
   if(auto node=find(rigRoot,key))local(node)=solution.pieces[k];
  }
  if(auto node=find(rigRoot,side?"FCA_CordR":"FCA_CordL"))local(node)=solution.cord;
 }
 if(auto latch=find(rigRoot,"FCA_Latch"))local(latch).p.z=r.latched()?1.87f:0;
 for(int j=0;j<5;j++){
  char key[24];sprintf_s(key,"FCA_Shaft%d",j);
  auto node=find(rigRoot,key);if(!node)continue;
  bool flying=test.flying&&test.shot.item==r.index&&test.shot.ammo==j;
  bool loadedArrow=r.visible()&&j==a;
  show(node,loadedArrow||flying);
  if(flying){
   auto t=look(test.p-unit(test.v)*w.length,test.v,test.shot.up);
   local(node)=relative(r.frame,t);
  }else if(loadedArrow)local(node)=relative(r.frame,r.shaft);
 }
 // Optional ballistic trajectory arc: shows exact arrow/bolt path while aiming.
 const bool arcActive=showArc&&((r.state==Drawing&&r.charge>=.16f)||r.state==Loaded);
 Vec arcStart{},arcVel{};
 if(arcActive){
  float d=w.bolt()?1.f:r.charge;
  float spd=(a==4?1.f:loads[std::clamp(a,0,3)].speed)*w.speed*(.26f+.74f*std::sqrt(d));
  arcStart=socket(r.shaft,w.length);
  arcVel=rotate(r.shaft,Y)*spd;
 }
 bool arcStopped=false;
 Vec prevArc=arcStart;
 for(int k=0;k<16;++k){
  char key[16];sprintf_s(key,"FCA_Arc%d",k);
  auto node=find(rigRoot,key);if(!node)continue;
  if(!arcActive||arcStopped){show(node,false);continue;}
  float t=float(k+1)*.030f;
  Vec next=arcStart+arcVel*t-Z*(343.f*t*t);
  Vec hit{},normal{};void* hitNode=nullptr;
  if(scene::traceSegment(prevArc,next,hit,normal,hitNode)){
   next=hit;arcStopped=true;
  }
  Vec vel=arcVel-Z*(686.f*t);
  show(node,true);
  local(node)=relative(r.frame,look(next,vel,Z));
  prevArc=next;
 }
 if(auto q=find(rigRoot,"FCA_Quiver")){
  show(q,showAmmo);
  local(q)=relative(r.frame,hip);
 }
 if(auto node=find(rigRoot,"ProjectileNode"))local(node).p={0,r.string+w.length,w.shelf};
 scene::setWorld(rigRoot,r.frame);
}
