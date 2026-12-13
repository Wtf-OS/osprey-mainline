path = "/home/debian/osprey-port/lineage/device/motorola/msm8916-common/msm8916.mk"
with open(path, "r") as f:
    text = f.read()

# Replace the bad camera line
bad = "android.hardware.camera.provider@2.4-impl \\n    camera.device@1.0-impl"
good = "android.hardware.camera.provider@2.4-impl \\\n    camera.device@1.0-impl"
if bad in text:
    text = text.replace(bad, good)
    print("Found and replaced bad camera line!")
else:
    print("bad pattern not found directly, looking for literal backslash n...")
    # fallback
    parts = text.split("android.hardware.camera.provider@2.4-impl")
    if len(parts) > 1:
        # see what follows
        after = parts[1][:30]
        print("After camera provider:", repr(after))

with open(path, "w") as f:
    f.write(text)
