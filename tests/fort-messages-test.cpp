#define NOMINMAX
#include <windows.h>
#include <cassert>
#include <cstdio>
#include "../enclave-vr/fort_messages_save.hpp"
namespace {
using namespace fort_messages;
bool resolve(unsigned id,unsigned* saved){*saved=id+0x01000000;return true;}
}
int main(){
 using namespace fort_messages;const unsigned source=0x1021b44,first=0xff123456,second=0xff123457;
 fort_messages::Message a{source,first,0,true,"Fort Workbench. " + std::string(170,'x'),{{0,"Open storage"},{3,"Store all Scrap Metal"}}};
 fort_messages::Message b{source,second,0,true,"Other workbench",{{0,"Close"}}};
 assert(inbox.push(a)&&inbox.push(b));
 double result=5;
 assert(inbox.poll(source,first,result)&&result==-1);
 assert(!inbox.poll(source,first-1,result));
 assert(!inbox.choose(inbox.messages.front().token+1,0));
 fc_settings::View v;render(inbox.messages.front(),0,0,v);
 assert(v.count==3&&strstr(v.rows[2].label,"Message text"));
 assert(inbox.choose(v.epoch,1));
 assert(inbox.poll(source,second,result)&&result==-1);
 auto saved=inbox;auto data=save::encode(saved);
 inbox={};assert(save::decode(data,resolve,inbox));
 assert(inbox.messages.size()==1&&inbox.replies.size()==1);
 assert(inbox.poll(source+0x01000000,first+0x01000000,result)&&result==3);
 assert(!inbox.poll(source+0x01000000,first+0x01000000,result));
 assert(inbox.choose(inbox.messages.front().token,0));
 assert(inbox.poll(source+0x01000000,second+0x01000000,result)&&result==0);
 data.pop_back();assert(!save::decode(data,resolve,inbox));
 assert(inbox.messages.empty()&&inbox.replies.empty());
 auto noLongerInstalled=+[](unsigned,unsigned*){return false;};
 assert(save::decode(save::encode(saved),noLongerInstalled,inbox));
 assert(inbox.messages.empty()&&inbox.replies.empty());
 b.body.assign(8192,'x');
 assert(!inbox.push(b));
 std::puts("Forts queue: original index, independent instances, pending and answered choices through save, form remap, truncated records, text pages passed.");
}
