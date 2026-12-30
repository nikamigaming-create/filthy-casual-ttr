#pragma once
#include <d3d9.h>
#include <algorithm>
#include "../scene_adapter.hpp"
// The game's skin shader has room for 18 bones a batch, and some of its own creatures bring more: a brahmin 26. The
// places beyond 18 lie in registers that happen to be free, all but one. Whatever hangs from that one is drawn at the
// player's eye, as a dark spike across the room. Here those few corners move to the nearest parent bone in their batch.
namespace skin_batches {
using scene::field;
constexpr unsigned char Spoilt=25;
constexpr unsigned PartitionKind=0x109E47C,BatchKind=0x109E470,BufferKind=0x10F017C,BatchSize=0x2C;
enum class Mend {Waiting,Done};              // a batch has no buffer until the first time it is drawn

// The place of the closest parent, or the first place if none of them is in this batch.
inline unsigned char parentPlace(void* const* bones,const unsigned short* inBatch,unsigned count){
 for(void* p=scene::parent(bones[inBatch[Spoilt]]);p;p=scene::parent(p))
  for(unsigned char k=0;k<std::min<unsigned>(count,Spoilt);k++)if(bones[inBatch[k]]==p)return k;
 return 0;
}
inline void move(void* buffer,unsigned corners,unsigned char to){
 if(field<unsigned>(buffer,0)!=BufferKind||field<unsigned>(buffer,0x20)!=1)return;
 const auto strides=field<unsigned*>(buffer,0x24);const auto chips=field<void**>(buffer,0x28);const auto layout=field<IDirect3DVertexDeclaration9*>(buffer,0x10);const int first=field<int>(buffer,0x38);
 if(!strides||!chips||!chips[0]||!layout||first<0)return;
 D3DVERTEXELEMENT9 part[MAXD3DDECLLENGTH+1]{};UINT parts=MAXD3DDECLLENGTH+1;if(FAILED(layout->GetDeclaration(part,&parts)))return;
 const auto end=part+parts,index=std::find_if(part,end,[](const D3DVERTEXELEMENT9& e){return e.Stream==0&&e.Usage==D3DDECLUSAGE_BLENDINDICES&&(e.Type==D3DDECLTYPE_D3DCOLOR||e.Type==D3DDECLTYPE_UBYTE4);});
 const unsigned stride=strides[0];const auto vertices=field<IDirect3DVertexBuffer9*>(chips[0],8);D3DVERTEXBUFFER_DESC size{};
 if(index==end||!vertices||index->Offset+4u>stride||FAILED(vertices->GetDesc(&size))||size.Pool==D3DPOOL_DEFAULT||(first+size_t(corners))*stride>size.Size)return;
 unsigned char* at=nullptr;if(FAILED(vertices->Lock(first*stride,corners*stride,reinterpret_cast<void**>(&at),0))||!at)return;
 for(unsigned k=0;k<corners;k++)std::replace(at+k*stride+index->Offset,at+k*stride+index->Offset+4,Spoilt,to);
 vertices->Unlock();
}
inline Mend mendSkin(void* skin){
 const auto partition=field<void*>(skin,0xC);const auto bones=field<void**>(skin,0x14);if(!partition||!bones||field<unsigned>(partition,0)!=PartitionKind)return Mend::Done;
 const unsigned count=field<unsigned>(partition,8);const auto batches=field<unsigned char*>(partition,0xC);if(!batches||count>64)return Mend::Done;
 for(unsigned i=0;i<count;i++){
  const auto batch=batches+i*BatchSize;if(field<unsigned>(batch,0)!=BatchKind)return Mend::Done;
  const auto inBatch=field<unsigned short*>(batch,4);const unsigned places=field<unsigned short>(batch,0x20);if(!inBatch||places<=Spoilt)continue;
  const auto buffer=field<void*>(batch,0x28);if(!buffer)return Mend::Waiting;
  move(buffer,field<unsigned short>(batch,0x1C),parentPlace(bones,inBatch,places));
 }
 return Mend::Done;
}
// Everything a creature wears. Mending twice does no harm.
inline Mend mend(void* node){
 if(!node)return Mend::Done;
 if(!reinterpret_cast<void*(__thiscall*)(void*)>(field<void**>(node,0)[3])(node)){const auto skin=field<void*>(node,0xBC);return skin?mendSkin(skin):Mend::Done;}
 const auto count=field<unsigned short>(node,0xA6);const auto children=field<void**>(node,0xA0);auto all=Mend::Done;if(count>4096||!children)return all;
 for(unsigned i=0;i<count;i++)if(children[i]&&mend(children[i])==Mend::Waiting)all=Mend::Waiting;return all;
}
}
