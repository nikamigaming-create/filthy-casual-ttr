#pragma once
namespace world_lighting_shaders {
inline constexpr char caster[]=R"HLSL(
row_major float4x4 Light:register(c0);
row_major float4x4 World:register(c5);
float4 RasterOffset:register(c4);
float4 GrassWind:register(c10),GrassScale:register(c11);
float4 GrassInstances[228]:register(c20);
float4 Alpha:register(c4);float4 Point:register(c5);sampler2D Mask:register(s0);
struct VSOut {float4 p:POSITION;float2 uv:TEXCOORD0;float2 zw:TEXCOORD1;float a:TEXCOORD2;float3 world:TEXCOORD3;};
VSOut vs(float3 p:POSITION,float2 uv:TEXCOORD0,float a:TEXCOORD1){VSOut o;float4 world=mul(World,float4(p,1));o.world=world.xyz;o.p=mul(Light,world);o.zw=o.p.zw;o.p.xy+=RasterOffset.xy*o.p.w;o.uv=uv;o.a=a;return o;}
VSOut opaque(float3 p:POSITION){return vs(p,float2(0,0),1);}
VSOut grass(float3 p:POSITION,float2 uv:TEXCOORD0,float windWeight:TEXCOORD1,float instance:TEXCOORD2){
 VSOut o;int index=(int)clamp(floor(instance),0,227);float4 at=GrassInstances[index];
 float3 world=p*(1+.01*at.w*GrassScale.xyz)+at.xyz;
 float bend=sin((at.x+at.y)/128+GrassWind.w)*GrassWind.z*windWeight*windWeight;
 world.xy+=bend*GrassWind.xy;
 o.world=world;o.p=mul(Light,float4(world,1));o.zw=o.p.zw;
 o.p.xy+=RasterOffset.xy*o.p.w;o.uv=uv;
 // Grass vertex alpha is a wind weight, not coverage. Only texture alpha
 // cuts the blades. Unused instances in the native capacity draw no pixels.
 o.a=index<GrassScale.w?1:-1;return o;
}
float4 ps(VSOut i):COLOR0{if(Alpha.x>0)clip(tex2D(Mask,i.uv).a*i.a-Alpha.y);float depth=Point.w>0?length(i.world-Point.xyz)*Point.w:i.zw.x/i.zw.y;
 return float4(depth,depth*depth,0,1);}
)HLSL";
inline constexpr char receiver[]=R"HLSL(
sampler2D Depth:register(s0);sampler2D Scene:register(s1);
sampler2D SunMiddleMap:register(s8);sampler2D SunFarMap:register(s5);sampler2D RoomMap0:register(s6);sampler2D RoomMap1:register(s7);
sampler2D SunMap:register(s2);sampler2D LampMap:register(s3);sampler2D Volume:register(s4);
row_major float4x4 InverseClip:register(c0);
row_major float4x4 Sun:register(c4);row_major float4x4 Lamp:register(c8);
float4 Shift:register(c12);float4 SunColour:register(c13);float4 SunDirection:register(c14);
float4 LampPosition:register(c15);float4 LampDirection:register(c16);float4 LampColour:register(c17);
float4 Modes:register(c18);float4 Texel:register(c19);
row_major float4x4 SunFar:register(c20);row_major float4x4 SunMiddle:register(c28);
float4 RoomPosition0:register(c24),RoomColour0:register(c25);
float4 RoomPosition1:register(c26),RoomColour1:register(c27);
float3 position(float2 uv,float z){float4 q=mul(InverseClip,float4(uv.x*2-1,1-uv.y*2,z,1));return q.xyz/max(q.w,.0000001);}
float visible(sampler2D map,float4 p,float bias){
 float3 q=p.xyz/max(p.w,.00001);float2 uv=q.xy*float2(.5,-.5)+.5;
 if(p.w<=0||min(uv.x,uv.y)<=0||max(uv.x,uv.y)>=1||q.z<0||q.z>1)return 1;
 return q.z-bias<=tex2Dlod(map,float4(uv,0,0)).r;
}
float filterShadow(sampler2D shadowMap,float4 p,float3 dx,float3 dy,bool surface){
 float3 q=p.xyz/max(p.w,.00001);float2 uv=q.xy*float2(.5,-.5)+.5;
 if(p.w<=0||q.z<0||q.z>1||max(abs(q.x),abs(q.y))>=.995)return 1;
 // Compare depth before interpolation. Filtering depth moments across a
 // large scene loses thin contacts and leaks light through blockers.
 float2 grid=uv*2048-.5,base=floor(grid),blend=frac(grid);
 float2 uvx=dx.xy*float2(.5,-.5),uvy=dy.xy*float2(.5,-.5);
 float determinant=uvx.x*uvy.y-uvx.y*uvy.x;
 float2 slope=float2(dx.z*uvy.y-dy.z*uvx.y,dy.z*uvx.x-dx.z*uvy.x)/(abs(determinant)>1e-14?determinant:1);
 // Receiver-plane depth follows the surface through each comparison tap.
 // This avoids stripe acne on sloped terrain without detaching thin shadows.
 float2 centre=(base+.5)/2048;
 float compare=q.z-Modes.z+clamp(dot(slope,centre-uv),-.01,.01);
 float2 step=clamp(slope/2048,-.01,.01);
 if(surface){
  float total=0;
  [unroll]for(int y=-1;y<=2;++y)[unroll]for(int x=-1;x<=2;++x){
   float2 offset=float2(x,y),at=(base+offset+.5)/2048;
   float depth=q.z-Modes.z+clamp(dot(slope,at-uv),-.01,.01);
   float2 weight=max(0,2-abs(offset-blend));
   total+=(depth<=tex2Dlod(shadowMap,float4(at,0,0)).r)*weight.x*weight.y;
  }
  return total/16;
 }
 float s00=compare<=tex2Dlod(shadowMap,float4((base+.5)/2048,0,0)).r;
 float s10=compare+step.x<=tex2Dlod(shadowMap,float4((base+float2(1.5,.5))/2048,0,0)).r;
 float s01=compare+step.y<=tex2Dlod(shadowMap,float4((base+float2(.5,1.5))/2048,0,0)).r;
 float s11=compare+step.x+step.y<=tex2Dlod(shadowMap,float4((base+1.5)/2048,0,0)).r;
 return lerp(lerp(s00,s10,blend.x),lerp(s01,s11,blend.x),blend.y);
}
// Nested world-space coverage, never a camera-frustum split. The overlap
// blends instead of switching a shadow off when a receiver leaves the near map.
float nearWeight(float4 p){float3 q=p.xyz/max(p.w,.00001);return q.z<=0||q.z>=1?0:1-smoothstep(.55,.93,max(abs(q.x),abs(q.y)));}
float filteredSun(float3 world,float3 dx,float3 dy,bool surface){
 float4 nearP=mul(Sun,float4(world,1));float nearBlend=nearWeight(nearP);
 if(nearBlend>=1)return filterShadow(SunMap,nearP,mul(Sun,float4(dx,0)).xyz,mul(Sun,float4(dy,0)).xyz,surface);
 float4 midP=mul(SunMiddle,float4(world,1));float midBlend=nearWeight(midP);
 float distant=midBlend>=1?filterShadow(SunMiddleMap,midP,mul(SunMiddle,float4(dx,0)).xyz,mul(SunMiddle,float4(dy,0)).xyz,surface):lerp(filterShadow(SunFarMap,mul(SunFar,float4(world,1)),mul(SunFar,float4(dx,0)).xyz,mul(SunFar,float4(dy,0)).xyz,surface),filterShadow(SunMiddleMap,midP,mul(SunMiddle,float4(dx,0)).xyz,mul(SunMiddle,float4(dy,0)).xyz,surface),midBlend);
 return nearBlend<=0?distant:lerp(distant,filterShadow(SunMap,nearP,mul(Sun,float4(dx,0)).xyz,mul(Sun,float4(dy,0)).xyz,surface),nearBlend);
}
float sunVisibility(float3 world){return filteredSun(world,0,0,false);}
// Six 90-degree faces in a 3x2 atlas. Basis matches matrix() exactly,
// including its Z-face up vector. No view-facing or head-dependent selection.
float2 roomUV(float3 d,out float2 lower,out float2 upper){
 float3 a=abs(d);float x,y,z,face;
 if(a.x>=a.y&&a.x>=a.z){z=a.x;x=d.x>0?d.y:-d.y;y=d.z;face=d.x>0?0:1;}
 else if(a.y>=a.z){z=a.y;x=d.y>0?-d.x:d.x;y=d.z;face=d.y>0?2:3;}
 else{z=a.z;x=d.z>0?d.x:-d.x;y=d.y;face=d.z>0?4:5;}
 float2 tile=float2(fmod(face,3),floor(face/3));float2 size=float2(1.0/3,0.5);
 lower=tile*size+float2(.5/1536,.5/1024);upper=(tile+1)*size-float2(.5/1536,.5/1024);
 return clamp((tile+float2(x,-y)/max(z,.001)*.5+.5)*size,lower,upper);
}
float roomVisibility(sampler2D map,float3 delta,float radius,bool filtered){
 float2 lower,upper;float2 uv=roomUV(delta,lower,upper);
 float compare=max(0,length(delta)-1.5)/max(radius,1);
 if(!filtered)return compare<=tex2Dlod(map,float4(uv,0,0)).r;
 float result=0;
 [unroll]for(int y=0;y<2;++y)[unroll]for(int x=0;x<2;++x){
  float2 at=clamp(uv+float2(x-.5,y-.5)*float2(1.0/1536,1.0/1024),lower,upper);
  result+=compare<=tex2Dlod(map,float4(at,0,0)).r;
 }
 return result*.25;
}
float roomAttenuation(float3 delta,float radius){float t=saturate(1-length(delta)/max(radius,1));return t*t;}
float phase(float cosine){float g=.35;float d=max(1+g*g-2*g*cosine,.01);return (1-g*g)*rsqrt(d*d*d);}
// Clip local integration to the light sphere: tiny lights must not fall
// between samples spread over a 4,200-unit camera ray.
float2 lightInterval(float3 ray,float3 centre,float radius,float end){
 float3 v=Shift.xyz-centre;float along=dot(v,ray);float disc=along*along-dot(v,v)+radius*radius;
 float h=sqrt(max(disc,0));float2 span=float2(max(0,-along-h),min(end,-along+h));
 return disc>0&&span.y>span.x?span:float2(0,0);
}
float3 pointVolume(sampler2D map,float4 light,float3 colour,float3 ray,float end){
 float2 span=lightInterval(ray,light.xyz,light.w,end);float step=(span.y-span.x)/16;float3 sum=0;
 if(step<=0)return 0;
 [loop]for(int i=0;i<16;++i){float t=span.x+(i+.5)*step;float3 delta=Shift.xyz+ray*t-light.xyz;
  float distance=max(length(delta),.01);float a=roomAttenuation(delta,light.w);
  sum+=colour*a*roomVisibility(map,delta,light.w,true)*phase(dot(-ray,delta/distance))*exp(-.00012*t)*(.00012*step);
 }
 return sum;
}
float4 volume(float2 uv:TEXCOORD0):COLOR0{
 float z=tex2D(Depth,uv).r;float3 end=position(uv,min(z,.99999));float distance=length(end);
 float lengthRay=min(distance,4200);float3 ray=end/max(distance,.0001);float3 sum=0;
 if(Modes.x>0){float step=lengthRay/48;float density=.000025;
  [loop]for(int i=0;i<48;++i){float t=(i+.5)*step;float3 p=Shift.xyz+ray*t;
   sum+=SunColour.rgb*sunVisibility(p)*phase(dot(-ray,SunDirection.xyz))*exp(-density*t)*(density*step*.35);
  }
 }
 if(Modes.y>0){float2 span=lightInterval(ray,LampPosition.xyz,LampPosition.w,lengthRay);float step=(span.y-span.x)/32;
  [loop]for(int i=0;i<32&&step>0;++i){float t=span.x+(i+.5)*step;float3 p=Shift.xyz+ray*t;float3 delta=p-LampPosition.xyz;float distance=max(length(delta),.01);
   float cone=smoothstep(LampDirection.w,LampColour.w,dot(delta/distance,LampDirection.xyz));
   float attenuation=(1-smoothstep(.72,1,distance/LampPosition.w))/(1+pow(distance/1000,2));
   sum+=LampColour.rgb*cone*attenuation*visible(LampMap,mul(Lamp,float4(p,1)),.0008)*phase(dot(-ray,delta/distance))*exp(-.00008*t)*(.00008*step*.5);
  }
 }
 if(RoomColour0.w>0)sum+=pointVolume(RoomMap0,RoomPosition0,RoomColour0.rgb,ray,lengthRay);
 if(RoomColour1.w>0)sum+=pointVolume(RoomMap1,RoomPosition1,RoomColour1.rgb,ray,lengthRay);
 // Alpha carries the sampled surface distance, not transmittance. Native fog
 // already attenuates the game. Do not fade its whole image a second time.
 return float4(sum,min(distance,60000));
}
float4 composite(float2 uv:TEXCOORD0):COLOR0{
 float z=tex2D(Depth,uv).r;float3 world=position(uv,z)+Shift.xyz;float3 base=tex2D(Scene,uv).rgb;
 float3 dx=ddx(world),dy=ddy(world);
 if(Modes.x>0&&Modes.w>0&&z>0&&z<.999999){float visibility=filteredSun(world,dx,dy,true);base*=lerp(.48,1,visibility);}
 if(Modes.w>0&&z>0&&z<.999999){
  float weight=0,blocked=0;
  if(RoomColour0.w>0){float3 delta=world-RoomPosition0.xyz;float w=roomAttenuation(delta,RoomPosition0.w)*dot(RoomColour0.rgb,float3(.2126,.7152,.0722));weight+=w;blocked+=w*(1-roomVisibility(RoomMap0,delta,RoomPosition0.w,true));}
  if(RoomColour1.w>0){float3 delta=world-RoomPosition1.xyz;float w=roomAttenuation(delta,RoomPosition1.w)*dot(RoomColour1.rgb,float3(.2126,.7152,.0722));weight+=w;blocked+=w*(1-roomVisibility(RoomMap1,delta,RoomPosition1.w,true));}
  // Preserve ambient and unselected native lights; do not black out a room.
  base*=1-.45*blocked/max(.15,weight);
 }
 if(Texel.z>0){
  // Bilateral bilinear reconstruction at actual low-resolution texel centres.
  // Sampling arbitrary offsets with point filtering previously made block seams.
  float targetDistance=min(length(position(uv,min(z,.99999))),60000);
  float2 grid=uv/Texel.xy-.5;float2 cell=floor(grid),f=frac(grid);float3 sum=0;float total=0;
  [unroll]for(int y=0;y<2;++y)[unroll]for(int x=0;x<2;++x){
   float2 at=(cell+float2(x,y)+.5)*Texel.xy;float4 sample=tex2Dlod(Volume,float4(at,0,0));
   float w=(x?f.x:1-f.x)*(y?f.y:1-f.y);
   w*=exp(-abs(sample.a-targetDistance)/max(2,targetDistance*.015));
   sum+=sample.rgb*w;total+=w;
  }
  if(total>.0001)base+=sum/total;
 }
 return float4(base,1);
}
)HLSL";
}

