from pathlib import Path
p=Path(__file__).parent/'stml0xx-accel.c';s=p.read_text()
s=s.replace('    u8 tx[MSG_SIZE], rx[MSG_SIZE];','    u8 tx[MSG_SIZE], rx[MSG_SIZE];\n    int lux, proximity;')
s=s.replace('static int reg_transfer(struct hub *h, u8 reg, u8 *buf, int len, bool read)', 'static int msg_transfer(struct hub *h, u8 type, u8 reg, u8 *buf, int len, bool read)')
s=s.replace('reg_transfer_once(h, read ? 1 : 2, reg, buf, len, read)', 'reg_transfer_once(h, type, reg, buf, len, read)')
s=s.replace('static ssize_t accel_xyz_show', '''static int reg_transfer(struct hub *h, u8 reg, u8 *buf, int len, bool read)
{
    return msg_transfer(h, read ? 1 : 2, reg, buf, len, read);
}

static ssize_t accel_xyz_show''')
a=s.index('    u8 data[2];',s.index('static ssize_t light_lux_show'));b=s.index('\n}',a)
s=s[:a]+'''    struct hub *h = dev_get_drvdata(dev);
    u8 packet[88];
    int ret = msg_transfer(h, 3, 0, packet, sizeof(packet), true);
    if (ret) return ret;
    if (packet[0] & 0x20) h->lux = get_unaligned_be16(packet + 42);
    return h->lux < 0 ? -EAGAIN : sysfs_emit(buf, "%u\\n", h->lux);'''+s[b:]
a=s.index('    struct hub *h',s.index('static ssize_t proximity_show'));b=s.index('\n}',a)
s=s[:a]+'''    struct hub *h = dev_get_drvdata(dev);
    u8 packet[88];
    int ret = msg_transfer(h, 4, 0, packet, sizeof(packet), true);
    if (ret) return ret;
    if (packet[0] & 2) {
        if (packet[6] > 2) return -ERANGE;
        h->proximity = packet[6];
    }
    return h->proximity < 0 ? -EAGAIN : sysfs_emit(buf, "%u\\n", h->proximity);'''+s[b:]
s=s.replace('    h->spi = spi;', '    h->spi = spi;\n    h->lux = h->proximity = -1;')
p.write_text(s)
