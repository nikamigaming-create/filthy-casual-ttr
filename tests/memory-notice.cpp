#include "../memory_notice.hpp"
#include <cstdio>

using namespace memory_notice;

static int failures=0;
static void check(bool ok,const char* what){
 if(!ok){std::printf("FAIL %s\n",what);failures++;}
}

int main(){
 const auto plenty=[]{return LowMegabytes+1;};
 const auto low=[]{return LowMegabytes-1;};
 Notice notice;
 ULONGLONG now=1000;
 check(!notice.due(now,plenty),"quiet with room to spare");
 check(!notice.due(now+1,low),"no second look within the check interval");
 now+=CheckEveryMs;
 check(notice.due(now,low),"tells the player when memory runs low");
 check(!notice.due(now+CheckEveryMs,low),"does not nag");
 check(notice.due(now+RepeatAfterMs,low),"says it again later");
 if(!failures)std::puts("PASS memory notice: quiet, tells, does not nag, repeats");
 return failures;
}
