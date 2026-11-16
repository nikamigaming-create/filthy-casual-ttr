#include <windows.h>
#include <d3dcompiler.h>
#include <cstring>
#include <cstdio>
#include "../world_lighting_shaders.hpp"
#pragma comment(lib,"d3dcompiler.lib")
int main(){
 struct Entry {const char* source;const char* entry;const char* profile;};
 Entry entries[]={{world_lighting_shaders::caster,"vs","vs_3_0"},{world_lighting_shaders::caster,"grass","vs_3_0"},{world_lighting_shaders::caster,"opaque","vs_3_0"},{world_lighting_shaders::caster,"ps","ps_3_0"},{world_lighting_shaders::receiver,"volume","ps_3_0"},{world_lighting_shaders::receiver,"composite","ps_3_0"}};
 for(auto& e:entries){ID3DBlob *code=nullptr,*error=nullptr;auto hr=D3DCompile(e.source,strlen(e.source),nullptr,nullptr,nullptr,e.entry,e.profile,D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&error);
  if(error){puts(static_cast<const char*>(error->GetBufferPointer()));error->Release();}if(FAILED(hr))return 1;
  printf("PASS %s %s: %zu bytes\n",e.entry,e.profile,code->GetBufferSize());code->Release();
 }
}
