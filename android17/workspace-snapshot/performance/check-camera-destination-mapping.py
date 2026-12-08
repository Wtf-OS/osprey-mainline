"""Check archived rejected minigbm candidate with a counting backend and real array."""
from pathlib import Path
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
root = Path('/home/debian/osprey-port/lineage/external/minigbm')
with tempfile.TemporaryDirectory() as directory:
    candidate = Path(directory)/'drv.c'
    candidate.write_bytes((perf/'destination-mapping-before-drv.c').read_bytes())
    subprocess.run(['patch','--batch','-p1','-d',directory],
                   input=(perf/'camera-destination-mapping-rejected.patch').read_bytes(),check=True)
    source = candidate.read_text()

def function(signature):
    start = source.index(signature)
    end = source.index('\n}', start) + 2
    return source[start:end]

code = r'''
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include "drv_helpers.h"
#include "drv_priv.h"
static int maps, unmaps, invalidates;
static bool fail_map;
void drv_log_prefix(enum drv_log_level level, const char *prefix, const char *file,
                    int line, const char *format, ...) {
 (void)level; (void)prefix; (void)file; (void)line; (void)format; abort();
}
static void *fake_map(struct bo *bo, struct vma *vma, uint32_t flags) {
 (void)bo; (void)flags;
 if(fail_map) return MAP_FAILED;
 maps++; vma->length=64; return calloc(1,64);
}
static int fake_unmap(struct bo *bo, struct vma *vma) {
 (void)bo; unmaps++; free(vma->addr); return 0;
}
uint32_t drv_bo_get_width(struct bo *bo) {return bo->meta.width;}
uint32_t drv_bo_get_height(struct bo *bo) {return bo->meta.height;}
uint32_t drv_bo_get_plane_offset(struct bo *bo, size_t plane) {return bo->meta.offsets[plane];}
int drv_bo_invalidate(struct bo *bo, struct mapping *mapping) {
 (void)bo; assert(mapping->refcount>0 && mapping->vma->refcount>0); invalidates++; return 0;
}
'''
code += '\n'.join(function(s) for s in [
    'static void drv_bo_mapping_destroy(', 'void *drv_bo_map(', 'int drv_bo_unmap('])
code += r'''
static struct backend backend = {.name="msm",.bo_map=fake_map,.bo_unmap=fake_unmap};
static struct driver drv;
static struct bo bo;
static const struct rectangle full={.x=0,.y=0,.width=8,.height=8};
static void init(void) {
 assert(maps==unmaps);
 drv=(struct driver){.backend=&backend};
 pthread_mutex_init(&drv.mappings_lock,NULL);
 drv.mappings=drv_array_init(sizeof(struct mapping));
 bo=(struct bo){.drv=&drv,.handle.u32=7,.meta={.width=8,.height=8,
 .format=DRM_FORMAT_NV12,.num_planes=2,.offsets={0,32},.use_flags=BO_USE_CAMERA_WRITE}};
 backend.name="msm"; fail_map=false;
}
static void finish(void) {
 drv_bo_mapping_destroy(&bo);
 assert(drv_array_size(drv.mappings)==0 && maps==unmaps);
 drv_array_destroy(drv.mappings);
 pthread_mutex_destroy(&drv.mappings_lock);
}
int main(void) {
 struct mapping *a,*b,*c;
 init(); int baseline=maps, inv=invalidates;
 for(int i=0;i<100;i++) {
  unsigned char *p=drv_bo_map(&bo,&full,BO_MAP_WRITE,&a,0);
  assert(p!=MAP_FAILED); *p=(unsigned char)i;
  assert(a->refcount==1); assert(drv_bo_unmap(&bo,a)==0);
  assert(a->refcount==0 && drv_array_size(drv.mappings)==1);
 }
 assert(maps==baseline+1 && invalidates==inv+100); finish();

 init();
 unsigned char *p=drv_bo_map(&bo,&full,BO_MAP_READ_WRITE,&a,0);
 assert(drv_bo_map(&bo,&full,BO_MAP_READ_WRITE,&b,1)==p+32 && a==b);
 assert(a->refcount==2); drv_bo_unmap(&bo,a); assert(b->refcount==1);
 struct rectangle partial=full; partial.width=4;
 assert(drv_bo_map(&bo,&partial,BO_MAP_READ_WRITE,&c,0)==p);
 assert(c!=b && c->vma==b->vma && b->vma->refcount==2);
 drv_bo_unmap(&bo,b); drv_bo_unmap(&bo,c);
 assert(drv_array_size(drv.mappings)==1 && a->vma->refcount==1);
 // Duplicate BO wrappers share the handle-owned VMA; destroying it uses existing cleanup.
 struct bo alias=bo;
 assert(drv_bo_map(&alias,&full,BO_MAP_READ_WRITE,&b,0)==p && a==b);
 drv_bo_unmap(&alias,b); drv_bo_mapping_destroy(&alias);
 assert(drv_array_size(drv.mappings)==0); finish();

 init();
 for(unsigned flags=1;flags<=BO_MAP_READ_WRITE;flags++) {
  assert(drv_bo_map(&bo,&full,flags,&a,0)!=MAP_FAILED); drv_bo_unmap(&bo,a);
 }
 assert(drv_array_size(drv.mappings)==3); finish();

 // Every exclusion must retain the previous immediate-unmap behavior.
 for(int variant=0;variant<6;variant++) {
  init(); struct rectangle rect=full; unsigned flags=BO_MAP_WRITE;
  if(variant==0)backend.name="other";
  if(variant==1)bo.meta.format=DRM_FORMAT_XRGB8888;
  if(variant==2)bo.meta.use_flags=BO_USE_TEXTURE;
  if(variant==3)rect.width=4;
  if(variant==4){rect.x=1;rect.width=7;}
  if(variant==5)flags|=8;
  assert(drv_bo_map(&bo,&rect,flags,&a,0)!=MAP_FAILED);
  drv_bo_unmap(&bo,a); assert(drv_array_size(drv.mappings)==0); finish();
 }
 init(); fail_map=true;
 assert(drv_bo_map(&bo,&full,BO_MAP_WRITE,&a,0)==MAP_FAILED && !a);
 assert(drv_array_size(drv.mappings)==0); fail_map=false;
 assert(drv_bo_map(&bo,&full,BO_MAP_WRITE,&a,0)!=MAP_FAILED);
 drv_bo_unmap(&bo,a); finish();
 puts("Destination map lifetime: reuse, references, planes, permissions, exclusions, failure and teardown passed");
}
'''
file = perf/'check-camera-destination-mapping.c'
file.write_text(code)
subprocess.run(['cc','-std=gnu11','-O1','-g','-Wall','-Wextra','-Werror',
    '-Wno-type-limits','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(root),
    '-I/usr/include/libdrm',str(file),str(root/'drv_array_helpers.c'),'-pthread',
    '-o',str(perf/'check-camera-destination-mapping')],check=True)
subprocess.run([str(perf/'check-camera-destination-mapping')],check=True)
