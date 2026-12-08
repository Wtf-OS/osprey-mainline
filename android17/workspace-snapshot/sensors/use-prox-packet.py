from pathlib import Path
p=Path(__file__).parent
f=p/'stml0xx-accel.c';s=f.read_text()
s=s.replace('reg_transfer_once(struct hub *h, u8 reg,', 'reg_transfer_once(struct hub *h, u8 type, u8 reg,')
s=s.replace('h->tx[2] = read ? 1 : 2;', 'h->tx[2] = type;')
s=s.replace('reg_transfer_once(h, reg, buf, len, read)', 'reg_transfer_once(h, read ? 1 : 2, reg, buf, len, read)')
s=s.replace('    u8 data;\n    int ret = reg_transfer(dev_get_drvdata(dev), 0x6c, &data, 1, true);', '''    struct hub *h = dev_get_drvdata(dev);
    u8 packet[88], data;
    int ret = reg_transfer_once(h, 4, 0, packet, sizeof(packet), true);
    if (ret) return ret;
    data = packet[6];''')
f.write_text(s)
