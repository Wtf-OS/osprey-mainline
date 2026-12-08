"""Add CPU cache maintenance for MSM_BO_CACHED objects to msm_gem.c (idempotent)."""
from pathlib import Path

path = Path.home() / 'osprey-port/linux-mainline-osprey/drivers/gpu/drm/msm/msm_gem.c'
text = path.read_text()
MARK = 'MSM_BO_CPU_SYNCED'
if MARK in text:
    print('already patched')
    raise SystemExit


def replace(before, after, count=1):
    global text
    assert text.count(before) == count, (before, text.count(before))
    text = text.replace(before, after)


replace('''static void update_lru_active(struct drm_gem_object *obj)''',
        '''/*
 * Objects the CPU and the non-coherent GPU both touch through the DMA API:
 * write-combined ones only need clean pages, cached ones also need
 * maintenance around each CPU access (see msm_gem_cpu_prep/fini).
 */
#define MSM_BO_CPU_SYNCED (MSM_BO_WC | MSM_BO_CACHED)

static void update_lru_active(struct drm_gem_object *obj)''')
replace('''		/* For non-cached buffers, ensure the new pages are clean
		 * because display controller, GPU, etc. are not coherent:
		 */
		if (msm_obj->flags & MSM_BO_WC)
			sync_for_device(msm_obj);''',
        '''		/* Ensure the new pages are clean because display
		 * controller, GPU, etc. are not coherent:
		 */
		if (msm_obj->flags & MSM_BO_CPU_SYNCED)
			sync_for_device(msm_obj);''')
replace('''			if (msm_obj->flags & MSM_BO_WC)
				sync_for_cpu(msm_obj);''',
        '''			if (msm_obj->flags & MSM_BO_CPU_SYNCED)
				sync_for_cpu(msm_obj);''')
replace('''	/* TODO cache maintenance */

	return 0;
}

int msm_gem_cpu_fini(struct drm_gem_object *obj)
{
	/* TODO cache maintenance */
	return 0;
}''', '''	/* The GPU is not coherent: drop stale CPU lines of cached objects. */
	if ((to_msm_bo(obj)->flags & MSM_BO_CACHE_MASK) == MSM_BO_CACHED) {
		struct msm_gem_object *msm_obj = to_msm_bo(obj);

		msm_gem_lock(obj);
		if (msm_obj->sgt)
			dma_sync_sgtable_for_cpu(obj->dev->dev, msm_obj->sgt,
						 DMA_BIDIRECTIONAL);
		msm_gem_unlock(obj);
	}

	return 0;
}

int msm_gem_cpu_fini(struct drm_gem_object *obj)
{
	/* Write back CPU stores to cached objects before the GPU uses them. */
	if ((to_msm_bo(obj)->flags & MSM_BO_CACHE_MASK) == MSM_BO_CACHED) {
		struct msm_gem_object *msm_obj = to_msm_bo(obj);

		msm_gem_lock(obj);
		if (msm_obj->sgt)
			dma_sync_sgtable_for_device(obj->dev->dev, msm_obj->sgt,
						    DMA_BIDIRECTIONAL);
		msm_gem_unlock(obj);
	}

	return 0;
}''')
path.write_text(text)
print('patched', path)
