"""Read legacy LE advertising reports from the captured HCI snoop file."""
from pathlib import Path
from collections import Counter
import json
import struct
import sys

def read(path):
    data = path.read_bytes()
    assert data[:16] == b'btsnoop\0\0\0\0\1\0\0\3\xea'
    offset = 16
    devices = {}
    events = Counter()
    while offset < len(data):
        assert offset + 24 <= len(data)
        original, included, flags, drops, timestamp = struct.unpack_from('>IIIIQ', data, offset)
        offset += 24
        assert included <= original and offset + included <= len(data)
        packet = data[offset:offset+included]
        offset += included
        if not packet or packet[0] != 4:
            continue
        events[hex(packet[1])] += 1
        if len(packet) < 5 or packet[1] != 0x3e or packet[3] != 2:
            continue
        pos = 5
        for _ in range(packet[4]):
            if pos + 9 > len(packet):
                break
            event_type, address_type = packet[pos:pos+2]
            address = packet[pos+2:pos+8][::-1].hex(':')
            length = packet[pos+8]
            pos += 9
            if pos + length + 1 > len(packet):
                break
            advertisement = packet[pos:pos+length]
            rssi = struct.unpack('b', packet[pos+length:pos+length+1])[0]
            pos += length + 1
            row = devices.setdefault(address, dict(address=address, count=0, packets={}))
            row['count'] += 1
            row['rssi'] = rssi
            fields = []
            index = 0
            while index < len(advertisement):
                size = advertisement[index]
                if not size:
                    break
                assert index + 1 + size <= len(advertisement)
                kind = advertisement[index+1]
                value = advertisement[index+2:index+1+size]
                field = dict(type=hex(kind), hex=value.hex())
                if kind in (8, 9):
                    field['name'] = value.decode('utf-8', errors='replace')
                    row['name'] = field['name']
                fields.append(field)
                index += 1 + size
            row['packets'][advertisement.hex()] = fields
    return dict(file=str(path), events=dict(events), devices=list(devices.values()))

if __name__ == '__main__':
    for arg in sys.argv[1:]:
        path = Path(arg)
        result = read(path)
        path.with_suffix('.advertisements.json').write_text(json.dumps(result, indent=2)+'\n')
        print('File:', path.name, 'events:', result['events'])
        for row in result['devices']:
            print(row['address'], row.get('name', '(unnamed)'), row['count'], row['rssi'],
                  list(row['packets'])[:3])
