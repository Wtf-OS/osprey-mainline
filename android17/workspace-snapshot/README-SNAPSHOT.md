# Android 17 workspace source snapshot

This directory copies source code, build scripts, configuration, and selected
manifests from `android17-port` in the Windows workspace. Paths are relative to
that directory. The working checkout remains the build input.

Large ROM images, packages, phone backups, recordings, logs, diagnostic UI
dumps, and generated binaries are kept outside this public repository. Do not
remove the original workspace based on this source snapshot alone.

`../workspace-patches` records local changes in components without a Wtf-OS
fork, with the original base commits in `bases.json`.
`../workspace-local-manifests` records the active WSL local manifests.
`../wsl-untracked-source` preserves local source backups and kernel artifact
metadata that were outside Git in WSL.
