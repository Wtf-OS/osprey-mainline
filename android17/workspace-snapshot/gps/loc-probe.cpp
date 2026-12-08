#include "qmi-probe-backend.h"
#include <cstdio>
#include <cassert>
int main() {
 QmiBackend q; uint8_t cid=0;
 assert(!QmiReply::parse({2,255,255}).valid);
 if (!q.allocate(16,cid)) {puts("LOC allocation failed");return 1;}
 printf("LOC client=%u\n",cid);
 auto r=q.request(16,cid,0x4b);
 printf("Get Operation Mode valid=%d error=%u\n",r.valid,r.error);
 auto end=q.request(0,0,0x23,{1,2,0,16,cid});
 printf("Release valid=%d error=%u\n",end.valid,end.error);
}
