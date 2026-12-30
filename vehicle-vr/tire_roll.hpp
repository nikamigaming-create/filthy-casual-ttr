#pragma once
// Ground travel drives the four terminal wheel skin bones on the supported 8b
// rigs. Use each contact's signed path so inside/outside tires differ in turns.
namespace tire_roll {
struct Wheel {void* bone{}; scene::Vec prev{}; float angle{};};
inline void publish(void* root,const vehicle_fleet::Model* model,float steer){
 if(!root||!model)return;
 float radius=!strcmp(model->form,"008966")?28.5f:!strcmp(model->form,"006CB3")?29.5f:
              !strcmp(model->form,"00E3DC")?52.f:0;
 if(!radius)return;
 static Wheel wheels[4]{};
 static void* vehicle{};static unsigned ref{};
 if(root!=vehicle||ref!=car->id){for(auto& wheel:wheels)wheel={};vehicle=root;ref=car->id;}
 auto basis=scene::world(root);if(!(basis.scale>.05f&&basis.scale<10.f))return;
 auto axles=vehicle_fleet::stockAxles(*model);
 for(int i=0;i<4;i++){
  auto bone=scene::find(root,axles.nodes[i]);if(!bone)continue;
  auto& w=wheels[i];auto t=scene::world(bone);
  auto delta=t.p-w.prev;
  float yaw=i<2?std::clamp(steer,-1.f,1.f)*.46f:0.f;
  float c=std::cos(yaw),s=std::sin(yaw);
  auto forward=scene::rotate(basis,{s,c,0});
  if(bone==w.bone&&scene::distance(delta,{})<80)
   w.angle=std::remainder(w.angle-knee_steering::dot(delta,forward)/(radius*basis.scale),6.2831853f);
  w.prev=t.p;w.bone=bone;
  // Bind X is the axle, Y points down and Z forward.
  float a=w.angle-1.57079633f,ca=std::cos(a),sa=std::sin(a);
  mounted_frame::Mat spin={{{c,s*ca,-s*sa},{-s,c*ca,-c*sa},{0,sa,ca}}};
  knee_steering::orient(bone,mounted_frame::mul(knee_steering::rotation(basis),spin));
 }
}
}
