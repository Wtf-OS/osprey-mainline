"""Allocate CPU-read encoder RGB sources as cached MSM BOs with explicit cache sync (idempotent).

The V4L2 Codec2 encoder converts RGBA screen buffers to NV12 on the CPU. Reading them from
write-combined memory costs ~72 ms per 720x1280 frame on MSM8916. A cached mapping is only
coherent with the non-coherent Adreno if each CPU access is bracketed by
DRM_MSM_GEM_CPU_PREP (invalidate) and DRM_MSM_GEM_CPU_FINI (clean); the kernel side of that
lives in drivers/gpu/drm/msm/msm_gem.c (see patch-kernel.py).
"""
from pathlib import Path

path = Path.home() / 'osprey-port/lineage/external/minigbm/msm.c'
text = path.read_text()
MARK = 'encoder_rgb_formats'
if MARK in text:
    print('already patched')
    raise SystemExit


def replace(before, after):
    global text
    assert text.count(before) == 1, before
    text = text.replace(before, after)


replace('''#include <sys/mman.h>
#include <xf86drm.h>
''', '''#include <sys/mman.h>
#include <time.h>
#include <xf86drm.h>
''')
replace('''#define MSM_UBWC_TILING 1
''', '''#define MSM_UBWC_TILING 1

#ifndef MSM_INFO_GET_FLAGS
#define MSM_INFO_GET_FLAGS 0x05
#endif
''')
replace('''static int msm_bo_create_for_modifier(''', '''/*
 * RGB screen captures for video encoders are converted to YUV by the CPU. Reading
 * write-combined memory is an order of magnitude slower than reading cached memory, so
 * these use cached BOs, kept coherent by msm_bo_invalidate() and msm_bo_unmap().
 */
static bool msm_encoder_rgb_source(const struct bo *bo)
{
	switch (bo->meta.format) {
	case DRM_FORMAT_ABGR8888:
	case DRM_FORMAT_XBGR8888:
	case DRM_FORMAT_ARGB8888:
	case DRM_FORMAT_XRGB8888:
		break;
	default:
		return false;
	}
	return (bo->meta.use_flags & BO_USE_HW_VIDEO_ENCODER) &&
	       (bo->meta.use_flags & BO_USE_SW_READ_OFTEN) &&
	       !(bo->meta.use_flags & BO_USE_PROTECTED);
}

static bool msm_bo_needs_cpu_sync(const struct bo *bo)
{
	return bo->meta.cached && !msm_cpu_only_blob(bo);
}

static int msm_bo_create_for_modifier(''')
replace('''    /* Cached CPU-only blobs never reach devices needing cache maintenance. */
    bo->meta.cached = modifier == DRM_FORMAT_MOD_LINEAR && msm_cpu_only_blob(bo);
    req.flags = bo->meta.cached ? MSM_BO_CACHED : (MSM_BO_WC | MSM_BO_SCANOUT);''',
        '''    /* Cached CPU-only blobs never reach devices needing cache maintenance. */
    bo->meta.cached = modifier == DRM_FORMAT_MOD_LINEAR &&
                      (msm_cpu_only_blob(bo) || msm_encoder_rgb_source(bo));
    if (!bo->meta.cached)
        req.flags = MSM_BO_WC | MSM_BO_SCANOUT;
    else if (msm_cpu_only_blob(bo))
        req.flags = MSM_BO_CACHED;
    else
        req.flags = MSM_BO_CACHED | MSM_BO_SCANOUT;''')
replace('''	vma->length = bo->meta.total_size;

	return mmap(0, bo->meta.total_size, drv_get_prot(map_flags), MAP_SHARED, bo->drv->fd,
		    req.offset);
}
''', '''	vma->length = bo->meta.total_size;

	/* Imported BOs do not carry the allocator's cache choice; ask the kernel. */
	struct drm_msm_gem_info flags = { .handle = bo->handle.u32, .flags = MSM_INFO_GET_FLAGS };
	if (!drmIoctl(bo->drv->fd, DRM_IOCTL_MSM_GEM_INFO, &flags))
		bo->meta.cached = (flags.offset & MSM_BO_CACHE_MASK) == MSM_BO_CACHED;

	return mmap(0, bo->meta.total_size, drv_get_prot(map_flags), MAP_SHARED, bo->drv->fd,
		    req.offset);
}

static int msm_bo_invalidate(struct bo *bo, struct mapping *mapping)
{
	struct drm_msm_gem_cpu_prep req = { .handle = bo->handle.u32, .op = MSM_PREP_READ };
	struct timespec now;
	int ret;

	if (!msm_bo_needs_cpu_sync(bo))
		return 0;

	if (mapping->vma->map_flags & BO_MAP_WRITE)
		req.op |= MSM_PREP_WRITE;
	/* The timeout is an absolute CLOCK_MONOTONIC time. */
	clock_gettime(CLOCK_MONOTONIC, &now);
	req.timeout.tv_sec = now.tv_sec + 1;
	req.timeout.tv_nsec = now.tv_nsec;
	ret = drmIoctl(bo->drv->fd, DRM_IOCTL_MSM_GEM_CPU_PREP, &req);
	if (ret)
		drv_loge("DRM_IOCTL_MSM_GEM_CPU_PREP failed with %s\\n", strerror(errno));
	return ret ? -errno : 0;
}

static int msm_bo_unmap(struct bo *bo, struct vma *vma)
{
	if (msm_bo_needs_cpu_sync(bo) && (vma->map_flags & BO_MAP_WRITE)) {
		struct drm_msm_gem_cpu_fini req = { .handle = bo->handle.u32 };

		if (drmIoctl(bo->drv->fd, DRM_IOCTL_MSM_GEM_CPU_FINI, &req))
			drv_loge("DRM_IOCTL_MSM_GEM_CPU_FINI failed with %s\\n", strerror(errno));
	}
	return drv_bo_munmap(bo, vma);
}
''')
replace('''	.bo_map = msm_bo_map,
	.bo_unmap = drv_bo_munmap,''', '''	.bo_map = msm_bo_map,
	.bo_unmap = msm_bo_unmap,
	.bo_invalidate = msm_bo_invalidate,''')
replace('''	drv_modify_combination(drv, DRM_FORMAT_NV12, &LINEAR_METADATA,
			       BO_USE_CAMERA_READ | BO_USE_CAMERA_WRITE | BO_USE_SCANOUT |
				   BO_USE_HW_VIDEO_ENCODER);''', '''	drv_modify_combination(drv, DRM_FORMAT_NV12, &LINEAR_METADATA,
			       BO_USE_CAMERA_READ | BO_USE_CAMERA_WRITE | BO_USE_SCANOUT |
				   BO_USE_HW_VIDEO_ENCODER);

	/*
	 * Keep the encoder usage on linear RGB screen captures. Without a combination
	 * cros_gralloc drops BO_USE_HW_VIDEO_ENCODER and msm_encoder_rgb_source() cannot
	 * tell these CPU-converted encoder inputs from ordinary render targets.
	 */
	for (size_t i = 0; i < ARRAY_SIZE(encoder_rgb_formats); i++)
		drv_modify_combination(drv, encoder_rgb_formats[i], &LINEAR_METADATA,
				       BO_USE_HW_VIDEO_ENCODER);''')
replace('''static const uint32_t texture_source_formats[]''',
        '''static const uint32_t encoder_rgb_formats[] = { DRM_FORMAT_ABGR8888, DRM_FORMAT_XBGR8888,
					       DRM_FORMAT_ARGB8888, DRM_FORMAT_XRGB8888 };

static const uint32_t texture_source_formats[]''')
path.write_text(text)
print('patched', path)
