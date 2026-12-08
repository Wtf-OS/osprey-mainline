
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
static void drv_bo_mapping_destroy(struct bo *bo)
{
	struct driver *drv = bo->drv;
	uint32_t idx = 0;

	/*
	 * This function is called right before the buffer is destroyed. It will free any mappings
	 * associated with the buffer.
	 */
	pthread_mutex_lock(&drv->mappings_lock);
	for (size_t plane = 0; plane < bo->meta.num_planes; plane++) {
		while (idx < drv_array_size(drv->mappings)) {
			struct mapping *mapping =
			    (struct mapping *)drv_array_at_idx(drv->mappings, idx);
			if (mapping->vma->handle != bo->handle.u32) {
				idx++;
				continue;
			}

			if (!--mapping->vma->refcount) {
				int ret = drv->backend->bo_unmap(bo, mapping->vma);
				if (ret) {
					pthread_mutex_unlock(&drv->mappings_lock);
					assert(ret);
					drv_loge("munmap failed\n");
					return;
				}

				free(mapping->vma);
			}

			/* This shrinks and shifts the array, so don't increment idx. */
			drv_array_remove(drv->mappings, idx);
		}
	}
	pthread_mutex_unlock(&drv->mappings_lock);
}
void *drv_bo_map(struct bo *bo, const struct rectangle *rect, uint32_t map_flags,
		 struct mapping **map_data, size_t plane)
{
	struct driver *drv = bo->drv;
	uint32_t i;
	uint8_t *addr;
	struct mapping mapping = { 0 };

	assert(rect->width >= 0);
	assert(rect->height >= 0);
	assert(rect->x + rect->width <= drv_bo_get_width(bo));
	assert(rect->y + rect->height <= drv_bo_get_height(bo));
	assert(BO_MAP_READ_WRITE & map_flags);
	/* No CPU access for protected buffers. */
	assert(!(bo->meta.use_flags & BO_USE_PROTECTED));

	if (bo->is_test_buffer)
		return MAP_FAILED;

	mapping.rect = *rect;
	mapping.refcount = 1;

	pthread_mutex_lock(&drv->mappings_lock);

	for (i = 0; i < drv_array_size(drv->mappings); i++) {
		struct mapping *prior = (struct mapping *)drv_array_at_idx(drv->mappings, i);
		if (prior->vma->handle != bo->handle.u32 || prior->vma->map_flags != map_flags)
			continue;

		if (rect->x != prior->rect.x || rect->y != prior->rect.y ||
		    rect->width != prior->rect.width || rect->height != prior->rect.height)
			continue;

		prior->refcount++;
		*map_data = prior;
		goto exact_match;
	}

	for (i = 0; i < drv_array_size(drv->mappings); i++) {
		struct mapping *prior = (struct mapping *)drv_array_at_idx(drv->mappings, i);
		if (prior->vma->handle != bo->handle.u32 || prior->vma->map_flags != map_flags)
			continue;

		prior->vma->refcount++;
		mapping.vma = prior->vma;
		goto success;
	}

	mapping.vma = calloc(1, sizeof(*mapping.vma));
	if (!mapping.vma) {
		*map_data = NULL;
		pthread_mutex_unlock(&drv->mappings_lock);
		return MAP_FAILED;
	}

	memcpy(mapping.vma->map_strides, bo->meta.strides, sizeof(mapping.vma->map_strides));
	addr = drv->backend->bo_map(bo, mapping.vma, map_flags);
	if (addr == MAP_FAILED) {
		*map_data = NULL;
		free(mapping.vma);
		pthread_mutex_unlock(&drv->mappings_lock);
		return MAP_FAILED;
	}

	mapping.vma->refcount = 1;
	mapping.vma->addr = addr;
	mapping.vma->handle = bo->handle.u32;
	mapping.vma->map_flags = map_flags;

success:
	*map_data = drv_array_append(drv->mappings, &mapping);
exact_match:
	drv_bo_invalidate(bo, *map_data);
	addr = (uint8_t *)((*map_data)->vma->addr);
	addr += drv_bo_get_plane_offset(bo, plane);
	pthread_mutex_unlock(&drv->mappings_lock);
	return (void *)addr;
}
int drv_bo_unmap(struct bo *bo, struct mapping *mapping)
{
	struct driver *drv = bo->drv;
	uint32_t i;
	int ret = 0;

	pthread_mutex_lock(&drv->mappings_lock);

	if (--mapping->refcount)
		goto out;

	/* Keep full camera views until GEM destruction to avoid refaulting every frame. */
	if (!strcmp(drv->backend->name, "msm") && bo->meta.format == DRM_FORMAT_NV12 &&
	    (bo->meta.use_flags & BO_USE_CAMERA_WRITE) &&
	    !(bo->meta.use_flags & BO_USE_PROTECTED) &&
	    !(mapping->vma->map_flags & ~BO_MAP_READ_WRITE) &&
	    !mapping->rect.x && !mapping->rect.y &&
	    mapping->rect.width == bo->meta.width && mapping->rect.height == bo->meta.height) {
		__sync_synchronize();
		goto out;
	}

	if (!--mapping->vma->refcount) {
		ret = drv->backend->bo_unmap(bo, mapping->vma);
		free(mapping->vma);
	}

	for (i = 0; i < drv_array_size(drv->mappings); i++) {
		if (mapping == (struct mapping *)drv_array_at_idx(drv->mappings, i)) {
			drv_array_remove(drv->mappings, i);
			break;
		}
	}

out:
	pthread_mutex_unlock(&drv->mappings_lock);
	return ret;
}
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
