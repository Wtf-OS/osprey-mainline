from pathlib import Path
p=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/gps')
header=Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/mainline-modem/radio/qmi-backend.h').read_text().replace('class QmiBackend {','class QmiBackend {\npublic:')
(p/'qmi-probe-backend.h').write_text(header)
(p/'loc-probe.cpp').write_text('''#include "qmi-probe-backend.h"
#include <cstdio>
#include <cassert>
int main() {
 QmiBackend q; uint8_t cid=0;
 assert(!QmiReply::parse({2,255,255}).valid);
 if (!q.allocate(16,cid)) {puts("LOC allocation failed");return 1;}
 printf("LOC client=%u\\n",cid);
 auto r=q.request(16,cid,0x4b);
 printf("Get Operation Mode valid=%d error=%u\\n",r.valid,r.error);
 auto end=q.request(0,0,0x23,{1,2,0,16,cid});
 printf("Release valid=%d error=%u\\n",end.valid,end.error);
}
''')