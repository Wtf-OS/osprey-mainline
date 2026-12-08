from pathlib import Path
import difflib
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp');perf=Path(__file__).resolve().parent
old=p.read_text();s=old
s=s.replace('    // Search the full range if the local peak is clipped or contrast collapses.', '    // shortcut: a local scan can miss a distant peak; continuous AF needs scene-change detection.')
needle='protected:\n\tint queueRequestDevice(Camera *camera, Request *request) override;';assert s.count(needle)==1
s=s.replace(needle,'protected:\n\tvoid releaseDevice(Camera *camera) override;\n\tint queueRequestDevice(Camera *camera, Request *request) override;')
needle='int SimplePipelineHandler::start(Camera *camera, [[maybe_unused]] const ControlList *controls)';assert s.count(needle)==1
s=s.replace(needle,'''void SimplePipelineHandler::releaseDevice(Camera *camera)
{
    // Retain focus across stream switches, but refocus when a client opens the camera again.
    cameraData(camera)->focusState_ = controls::AfStateIdle;
}

'''+needle)
(perf/'simple-before-af-reopen.cpp').write_text(old);p.write_text(s)
(perf/'camera-af-reopen.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
