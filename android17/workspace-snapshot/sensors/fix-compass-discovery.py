from pathlib import Path
p=Path(__file__).parent
f=p/'magnetometer.h';s=f.read_text()
old='            if (count == 1 && !strcmp(name, "ak09912")) { result = path; break; }'
new='''            bool matches = count == 1 && !strcmp(name, "ak09912");
            file = fopen((path + "/../of_node/compatible").c_str(), "re");
            if (file) {
                char compatible[64] = {};
                size_t size = fread(compatible, 1, sizeof(compatible) - 1, file);
                fclose(file);
                matches |= size > 0 && !strcmp(compatible, "asahi-kasei,ak09912");
            }
            if (matches) { result = path; break; }'''
assert old in s;s=s.replace(old,new);f.write_text(s)
(Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/mainline-sensors/include/sensors-impl')/'magnetometer.h').write_text(s)
