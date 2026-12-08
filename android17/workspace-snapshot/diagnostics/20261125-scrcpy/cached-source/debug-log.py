"""Temporarily log RGB allocation decisions in minigbm msm.c (remove with --remove)."""
from pathlib import Path
import sys

path = Path.home() / 'osprey-port/lineage/external/minigbm/msm.c'
text = path.read_text()
anchor = '''	req.size = bo->meta.total_size;

	ret = drmIoctl(bo->drv->fd, DRM_IOCTL_MSM_GEM_NEW, &req);'''
log = '''	req.size = bo->meta.total_size;
	/* OSPREY-DEBUG */ if (bo->meta.height >= 480)
		drv_loge("osprey-debug: %ux%u fmt=%.4s use=0x%llx mod=0x%llx cached=%d flags=0x%x",
			 bo->meta.width, bo->meta.height, (const char *)&bo->meta.format,
			 (unsigned long long)bo->meta.use_flags, (unsigned long long)modifier,
			 bo->meta.cached, req.flags);

	ret = drmIoctl(bo->drv->fd, DRM_IOCTL_MSM_GEM_NEW, &req);'''
if '--remove' in sys.argv:
    text = text.replace(log, anchor)
elif 'OSPREY-DEBUG' not in text:
    assert text.count(anchor) == 1
    text = text.replace(anchor, log)
path.write_text(text)
print('debug log', 'removed' if '--remove' in sys.argv else 'present')
