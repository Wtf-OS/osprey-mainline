from pathlib import Path
p=Path(__file__).parent/'stml0xx-accel.c'
s=p.read_text().replace('static int reg_transfer(struct hub *h,', 'static int reg_transfer_once(struct hub *h,',1)
needle='static ssize_t accel_xyz_show'
s=s.replace(needle,'''static int reg_transfer(struct hub *h, u8 reg, u8 *buf, int len, bool read)
{
    int ret, attempt;
    for (attempt = 0; attempt < 5; attempt++) {
        ret = reg_transfer_once(h, reg, buf, len, read);
        if (!ret || ret == -EINVAL) return ret;
        msleep(20);
    }
    return ret;
}

'''+needle)
p.write_text(s)
