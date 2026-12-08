"""Preserve legacy advertising updates when no new SCAN_RSP arrives."""
from pathlib import Path
import subprocess

root = Path.home()/'osprey-port/lineage/packages/modules/Bluetooth'
path = root/'android/app/src/com/android/bluetooth/le_scan/ScanController.java'
old = '''            boolean requiresScanResponse =
                    (eventType & ET_SCANNABLE_MASK) != 0
                            && !isScanResponse
                            && !mIsMsftAdvMonitorEnabled;'''
new = '''            // Legacy advertisers may update service data without another SCAN_RSP.
            boolean requiresScanResponse =
                    !settings.getLegacy()
                            && (eventType & ET_SCANNABLE_MASK) != 0
                            && !isScanResponse
                            && !mIsMsftAdvMonitorEnabled;'''
text = path.read_text()
assert text.count(old) == 1
assert 'client.getHasDisavowedLocation()' in text
assert 'ScanUtil.hasScanResultPermission(mAdapterService, client)' in text
path.write_text(text.replace(old, new))
patch = subprocess.check_output(['git', '-c', 'core.autocrlf=false', '-c', 'core.fileMode=false',
    '-C', str(root), 'diff', '--', str(path.relative_to(root))])
Path(__file__).with_suffix('.patch').write_bytes(patch)
print('Legacy scan fallback updated; permission and application filters retained.')
