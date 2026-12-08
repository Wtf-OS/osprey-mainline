"""Keep Android autosuspend from tearing down an active ChipIdea USB bus."""
from pathlib import Path
import subprocess

kernel = Path.home() / 'osprey-port/linux-mainline-osprey'

def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (path, old)
    path.write_text(text.replace(old, new))

header = kernel / 'drivers/usb/chipidea/ci.h'
replace(header, ' * @driver: gadget driver', ' * @gadget_wakeup: holds off autosuspend while the USB bus is active\n * @driver: gadget driver')
replace(header, '\tstruct usb_gadget\t\tgadget;', '\tstruct usb_gadget\t\tgadget;\n\tstruct wakeup_source\t\t*gadget_wakeup;')
source = kernel / 'drivers/usb/chipidea/udc.c'
replace(source, '#include <linux/pm_runtime.h>', '#include <linux/pm_runtime.h>\n#include <linux/pm_wakeup.h>')
replace(source, '\tci->gadget.speed = USB_SPEED_UNKNOWN;\n\tci->remote_wakeup = 0;', '\t__pm_relax(ci->gadget_wakeup);\n\tci->gadget.speed = USB_SPEED_UNKNOWN;\n\tci->remote_wakeup = 0;')
replace(source, '\t\tif (USBi_PCI & intr) {', '''		if (USBi_PCI & intr) {
			/* Android autosuspend must wait for an idle USB bus. */
			if (hw_read(ci, OP_PORTSC, PORTSC_CCS))
				__pm_stay_awake(ci->gadget_wakeup);
			else
				__pm_relax(ci->gadget_wakeup);''')
replace(source, '\t\tif ((USBi_SLI & intr) && !(ci->suspended)) {', '\t\tif ((USBi_SLI & intr) && !(ci->suspended)) {\n\t\t\t__pm_relax(ci->gadget_wakeup);')
replace(source, '\tusb_del_gadget_udc(&ci->gadget);', '\tusb_del_gadget_udc(&ci->gadget);\n\twakeup_source_unregister(ci->gadget_wakeup);')
replace(source, '\tret = udc_start(ci);\n\tif (!ret)\n\t\tci->roles[CI_ROLE_GADGET] = rdrv;', '''	ci->gadget_wakeup = wakeup_source_register(ci->dev, "ci_hdrc-usb-active");
	if (IS_ENABLED(CONFIG_PM_SLEEP) && !ci->gadget_wakeup)
		return -ENOMEM;

	ret = udc_start(ci);
	if (!ret)
		ci->roles[CI_ROLE_GADGET] = rdrv;
	else
		wakeup_source_unregister(ci->gadget_wakeup);''')
text = source.read_text()
assert text.count('__pm_stay_awake(ci->gadget_wakeup)') == 1
assert text.count('__pm_relax(ci->gadget_wakeup)') == 3
assert text.count('wakeup_source_unregister(ci->gadget_wakeup)') == 2
patch = Path(__file__).with_suffix('.patch')
patch.write_bytes(subprocess.check_output(['git', '-C', str(kernel), 'diff', '--',
    'drivers/usb/chipidea/ci.h', 'drivers/usb/chipidea/udc.c']))
print('USB activity owns a wakeup source; suspend, disconnect and teardown release it.')
