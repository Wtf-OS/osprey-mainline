# A17 graphics boot-loop

`tombstone_47` and `tombstone_48` both show SurfaceFlinger aborting in
GaneshBackendTexture with format 5, writable 720x1280 buffer.

The device set `ro.surface_flinger.default_composition_pixel_format=5`.
CompositionEngine RenderSurface honors this property. Skia's
`src/gpu/ganesh/gl/AHardwareBufferGL.cpp:GetGLBackendFormat` maps unknown
formats, including BGRA 5, to an external texture. `MakeGLBackendTexture`
rejects that format when `isRenderable` is true. Thus the import fails before
the fatal assertion in RenderEngine; the assertion is correctly retained.

Use RGBA 1, which Skia maps to GL_RGBA8. minigbm msm supports its
DRM_FORMAT_ABGR8888 storage. No GPU acceleration or error check was disabled.
The installed build.prop differs by this property only, with its owner,
mode and SELinux label restored. The source device mainline.mk matches.

Runtime evidence: sys.boot_completed=1, bootanim stopped, SurfaceFlinger PID
639 unchanged over multiple observations, empty current crash log, Wi-Fi
VALIDATED, user confirmed GUI and touch. Screenshot downloaded from
Pictures/Screenshots/Screenshot_20261011-154017_Ustawienia.png.
