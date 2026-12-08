from pathlib import Path
import difflib
import hashlib
import json

root = Path.home()/'osprey-port/linux-mainline-osprey'
here = Path(__file__).resolve().parent
relative = 'drivers/power/supply/fan54046-monitor.c'
path = root/relative
before = path.read_text()
assert 'static irqreturn_t fan_irq' not in before, 'Patch already applied'
after = before.replace('#include <linux/pm.h>',
    '#include <linux/pm.h>\n#include <linux/interrupt.h>')
after = after.replace(' int online, status, ret;\n mutex_lock(&fan->pm_lock);\n ret = fan_read_status',
    ' int online, status, ret;\n mutex_lock(&fan->pm_lock);\n'
    ' if (fan->suspended) { mutex_unlock(&fan->pm_lock); return; }\n ret = fan_read_status')
assert after.count('if (fan->suspended) {') == 1
after = after.replace('static void fan_cancel(void *data)', '''static irqreturn_t fan_irq(int irq, void *data)
{
 struct fan_monitor *fan = data;
 /* I2C may still be suspended; resume/poll performs the actual status read. */
 pm_wakeup_event(&fan->client->dev, 1000);
 mod_delayed_work(system_wq, &fan->work, 0);
 return IRQ_HANDLED;
}
static void fan_cancel(void *data)''')
after = after.replace('  device_init_wakeup(fan->charge.dev, false);',
    '  if (!(fan->client->flags & I2C_CLIENT_WAKE))\n   device_init_wakeup(fan->charge.dev, false);')
after = after.replace(' if (control_charging) {\n  ret = device_init_wakeup(&client->dev, true);',
    ' if (control_charging && !(client->flags & I2C_CLIENT_WAKE)) {\n  ret = device_init_wakeup(&client->dev, true);')
after = after.replace('  if (control_charging) device_init_wakeup(&client->dev, false);',
    '  if (control_charging && !(client->flags & I2C_CLIENT_WAKE))\n   device_init_wakeup(&client->dev, false);')
needle = ' ret = devm_add_action_or_reset(&client->dev, fan_cancel, fan);\n if (ret) return ret;\n'
assert after.count(needle) == 1
after = after.replace(needle, needle+''' if (client->irq > 0) {
  ret = devm_request_threaded_irq(&client->dev, client->irq, NULL, fan_irq,
        IRQF_TRIGGER_FALLING | IRQF_TRIGGER_RISING | IRQF_ONESHOT,
        "fan5404x-status", fan);
  if (ret) return dev_err_probe(&client->dev, ret, "Status IRQ request failed\\n");
 }
''')
dt_relative = 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dts'
dt_path = root/dt_relative
dt_before = dt_path.read_text()
assert 'fan_charger_irq_default' not in dt_before
dt_after = dt_before+'''
/* FAN54053 STAT wiring and both-edge trigger from Motorola's osprey tree. */
&fan_charger {
 interrupts-extended = <&tlmm 62 IRQ_TYPE_EDGE_BOTH>;
 pinctrl-names = "default";
 pinctrl-0 = <&fan_charger_irq_default>;
 wakeup-source;
};

&tlmm {
 fan_charger_irq_default: fan-charger-irq-default-state {
  pins = "gpio62";
  function = "gpio";
  drive-strength = <2>;
  bias-pull-up;
 };
};
'''
patch = ''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
                                    'a/'+relative,'b/'+relative))
patch += ''.join(difflib.unified_diff(dt_before.splitlines(True),dt_after.splitlines(True),
                                     'a/'+dt_relative,'b/'+dt_relative))
assert 'fan5404x_temp_charging(&fan->charge, 0);' in after
assert 'devm_pm_set_wake_irq' not in after and after.count('I2C_CLIENT_WAKE') == 3
assert after.index('if (fan->suspended) {') < after.index('ret = fan_read_status(fan, &online, &status);', after.index('static void fan_poll'))
(here/'charger-usb-wake.patch').write_text(patch)
path.write_text(after)
dt_path.write_text(dt_after)
(here/'charger-usb-wake-source.json').write_text(json.dumps({
    relative: hashlib.sha256(after.encode()).hexdigest(),
    dt_relative: hashlib.sha256(dt_after.encode()).hexdigest(),
    'irq_gpio': 62, 'thermal_safety_preserved': True,
},indent=2)+'\n')
print(patch)
