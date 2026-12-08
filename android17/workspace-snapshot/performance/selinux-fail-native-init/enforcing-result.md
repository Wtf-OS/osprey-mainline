# Android 17 mainline: persistent SELinux enforcing

- Final boot SHA256: `ba71906e0f4fc8bb427082b1bb50f995360668d0fdb91e821527b9741f528f79`.
- Verified after reboot: `getenforce=Enforcing`, `sys.boot_completed=1`, system root mounted read-only.
- Kernel, DTB and lk2nd bytes were preserved; only the inner Android boot command line changed.
- Loaded policy has no permissive hardware domains. Standard Lineage userdebug exceptions remain: `su`, `backuptool`.
- Camera preview produced advancing frames in enforcing; Aurora launched; Wi-Fi ping succeeded.
- ART verify compilation succeeded for Camera2 and Aurora after fixing the root mount to read-only. No system-file write allow was added.
- Final crash buffer was empty. Service AVC audit was empty; diagnostic `mount` from the shell generated expected restricted-path denials.
- One camera drain timeout occurred during screen/lock-state manipulation and the next preview worked. Full camera quality/video, SIM calls and long-term suspend were not tested.
- Existing compositor backlight `bl_power` DAC warnings remain separate from SELinux enforcement.

Evidence: `enforcing-ro-boot.txt`, `enforcing-ro-camera-final.txt`, `enforcing-ro-apps-final.txt`, `enforcing-loaded-policy.bin`.
