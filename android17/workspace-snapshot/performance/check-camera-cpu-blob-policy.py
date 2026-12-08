from pathlib import Path
import tempfile,subprocess
r=Path('/home/debian/osprey-port/lineage');s=(r/'external/minigbm/msm.c').read_text();start=s.index('static bool msm_cpu_only_blob(');a=s.index('{',start);end=a+1;depth=1
while depth:
 depth+=(s[end]=='{')-(s[end]=='}');end+=1
fn=s[start:end]
assert 'bo->meta.cached = modifier == DRM_FORMAT_MOD_LINEAR && msm_cpu_only_blob(bo);' in s
code='#include "drv_priv.h"\n#include <assert.h>\n#include <stdio.h>\n'+fn+"""
int main(void){
 struct bo bo={0};bo.meta.format=DRM_FORMAT_R8;bo.meta.height=1;
 const uint64_t bits[]={BO_USE_SW_READ_OFTEN,BO_USE_SW_READ_RARELY,BO_USE_SW_WRITE_OFTEN,BO_USE_SW_WRITE_RARELY};
 uint64_t cpu=0;for(unsigned n=0;n<4;n++)cpu|=bits[n];unsigned count=0;
 for(unsigned mask=0;mask<16;mask++)for(unsigned linear=0;linear<2;linear++){
  bo.meta.use_flags=linear?BO_USE_LINEAR:0;
  for(unsigned n=0;n<4;n++)if(mask&(1u<<n))bo.meta.use_flags|=bits[n];
  assert(msm_cpu_only_blob(&bo)==(mask!=0));count++;
  uint64_t allowed=bo.meta.use_flags;
  for(unsigned n=0;n<64;n++){uint64_t flag=UINT64_C(1)<<n;if(flag&(cpu|BO_USE_LINEAR))continue;bo.meta.use_flags=allowed|flag;assert(!msm_cpu_only_blob(&bo));count++;}
 }
 bo.meta.use_flags=cpu;
 for(unsigned h=0;h<5;h++){bo.meta.height=h;assert(msm_cpu_only_blob(&bo)==(h==1));count++;}
 bo.meta.height=1;
 const uint32_t formats[]={DRM_FORMAT_ARGB8888,DRM_FORMAT_XRGB8888,DRM_FORMAT_NV12,DRM_FORMAT_NV21,DRM_FORMAT_RGB565};
 for(unsigned n=0;n<5;n++){bo.meta.format=formats[n];assert(!msm_cpu_only_blob(&bo));count++;}
 printf("CPU blob cache: %u policy cases passed, hardware and unknown usage excluded\\n",count);
}
"""
with tempfile.TemporaryDirectory() as directory:
 p=Path(directory);(p/'check.c').write_text(code)
 command=['cc','-std=c11','-D_GNU_SOURCE','-Wall','-Wextra','-Werror','-I'+str(r/'external/minigbm'),'-I'+str(r/'external/libdrm'),'-I'+str(r/'external/libdrm/include/drm'),str(p/'check.c'),'-o',str(p/'check')]
 subprocess.run(command,check=True);subprocess.run([str(p/'check')],check=True)
