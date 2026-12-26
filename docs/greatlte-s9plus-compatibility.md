# GreatLTE compatibility assessment against the S9+ iOS 27 port

**Assessment date:** 2026-12-26

**Target:** Galaxy Note 8 SM-N950F/DS (`greatlte`, Exynos 8895)

**Reference:** [danstronics/ios27-s9plus-exynos](https://github.com/danstronics/ios27-s9plus-exynos), main at `73d94afac6dea464832684e8f014d9f9726a8b61`

## Result

The S9+ repository is a useful architectural and capability reference, not a
drop-in GreatLTE port. Its README identifies iOS 27.2.1 (24B156) on one
SM-G965F (`star2lte`, Exynos 9810, Mali-G72), built on Scion's kernel. Its
NOTICE pins Scion kernel commit
`5a71d08647b47ae160189fb4e99faa44806682f5` and Scion XNU commit
`1d68d4d47249369fdaaae949750a8960d7f9471d` (the XNU 12377/iOS 27 line).
GreatLTE's recorded phone boot is Darwin 22.6.0 / XNU
`8796.141.3~6` (iOS 16 generation); its workflow builds the 13.5 XNU
release with `MACHINE_CONFIG=GREATLTE`. The major XNU revision difference
means the S9+ kernel patches are not a safe patch-set transplant.

| Area | S9+ reference | GreatLTE evidence | Compatibility decision / gap |
|---|---|---|---|
| Board and CPU | `star2lte`, SM-G965F, Exynos 9810, Mali-G72. The S9+ guide says it shares the S9 chip and memory map, while retaining board-specific sensor, camera and panel settings. | SM-N950F/DS, Exynos 8895: Cortex-A53 + Mongoose M2, Note 8 live FDT and reserved-memory map. | Different SoC generation, CPU clusters and board MMIO. Do not import S9+ address tables, CPU bring-up, panel, sensor or camera setup. |
| Kernel / XNU | Scion kernel plus Scion XNU at the pinned commits above; iOS 27.2.1. | XNU 8796.141.3, 4 KiB pages, one tested A53; CI workflow pins macOS 13.5 and builds `GREATLTE`. | iOS 27 requires a separate XNU 12377 port and CPU-instruction/userland compatibility work. Do not treat it as a GreatLTE config switch. |
| Boot chain | Samsung S-Boot starts a boot image containing the S9-family HakiOS UEFI and `xnuloader`; the S9+ image uses the S9 loader with a `star2lte` board identity. | S-Boot enters the GreatLTE loader directly from BOOT/DTBH; `shim/greatlte` places XNU in the measured GreatLTE RAM window and builds its own ADT. | UEFI, Carbon/PSCI, image layout and loader code are not substitutes for the tested direct S-Boot handoff. Preserve GreatLTE's loader path. |
| Device tree / identity | iPhone 11 iOS 27.2.1 restore inputs plus S9+ board profile; the boot image is made from the phone's own template. | iPhone X (`iPhone10,3`/D22AP) iOS 16.7.16 product properties plus Note 8 live-FDT facts in `mkadt_greatlte.py`. | Do not reuse the iPhone 11 ADT, S9+ board nodes, panel geometry or memory map. Keep Apple identity inputs owner-supplied and outside Git. |
| Storage | S9+ report says its XNU UFS driver mounts the iOS system from SYSTEM and keeps `/private/var` in USERDATA. | GreatLTE has device-verified read-only UFS GPT enumeration; HFSX root mount, read/write path and iOS launch remain open. | UFS protocol concepts may inform review, but GreatLTE needs its own root path validation. No mount/write or partition action is authorized by this assessment. |
| Display and GPU | Mali-G72 acceleration, Metal/CoreAnimation integration, DPP scaling and a zero-copy display path are reported for the S9+ port. | GreatLTE presents an iPhone X-sized canvas through CPU framebuffer copies to DECON; no XNU GPU service is implemented or verified. | GPU drivers, memory pools, panel timing and display services are SoC/board-specific; no acceleration claim transfers. |
| Touch and keys | The S9-family port reports working touch; the S9 device record uses S6SY761 on USI03. | Note 8 uses Y661 on USI09/HSI2C, with its own rail sequence and `SweetHIDTouch` path. Latest notes say touch diagnostics are not currently visible; this does not establish whether controller events or userland handling are failing. | S6SY761 commands, bus setup and power sequence do not apply to Y661. Continue from GreatLTE's Samsung Y661 evidence and require fresh event/client evidence before changing calibration. |
| Firmware and Apple inputs | S9+ repo excludes Apple/Samsung binaries and requires the iPhone 11 IPSW plus device firmware verified against checksums; camera tables are fetched separately. | GreatLTE uses owner-provided iPhone X iOS 16.7.16 inputs. Previous read-only investigation found the Y661 app running in Samsung/Linux evidence; XNU has no firmware updater. | Do not copy firmware, restore images, device data or generated images. Keep GreatLTE's firmware state and licenses separate; do not send speculative Y661 update commands. |
| Userspace | The S9+ repo describes an iOS 27.2.1 root, injected graphics/system libraries and `looksmgr`. | GreatLTE has not yet demonstrated an HFSX root, `launchd`, SpringBoard or Hello screen; the current bring-up target documented for this project is iOS 16.7.16. | Establish the existing iOS 16 target first. An iOS 27 userland would need its own XNU, instruction rewriting, userspace integration and per-service bring-up evidence. |
| Validation | S9+ `TESTING.md` reports a single-phone kernel/UI test, but also says a complete clean install and real-phone `flash.sh` path were not tested. | GreatLTE has device-verified XNU startup and read-only GPT enumeration. Its latest recorded CI attempt for commit `50f8e0a` was cancelled; it is not evidence for the current HEAD. | Treat both reports as scoped evidence, not proof of a complete reproducible port. GreatLTE still needs a successful current-head build and device validation of root, UI, touch and keys. |

## Safe source-side improvement in this change

Historical GreatLTE CI run `41514591865` built a kernel while logging skipped
GreatLTE patches `0231-greatlte-hsi2c-touch-fix`,
`0232-greatlte-usi9-clock-mode` and
`0234-greatlte-touch-pmic-power`. The build workflow treated patch-skip text as
non-fatal, so a green build did not guarantee the intended board patch series
was present. `tools/verify-greatlte-patch-log.py` now makes the GreatLTE CI
job fail if any `*-greatlte-*.patch` lacks an apply record or is explicitly
skipped. It validates build provenance; it does not claim to fix touch or
replace a phone test.

The S9+ pinned XNU commit also makes its `starlte_sd` and `herolte_ufs` drivers
answer `DKIOCISSOLIDSTATE` with true. GreatLTE's Note 8 UFS has already read
the on-device GPT, but its shared UFS ioctl handler did not answer that query.
Patch `0236-greatlte-ufs-ssd-capability.patch` adds the same media-property
response for GreatLTE's flash device. This is metadata only; it does not
change UFS commands, writability or partition contents. It allows XNU's
storage policy to recognize flash media instead of falling back to rotating
disk behavior.

## Sources and next stop condition

- S9+ [README](https://github.com/danstronics/ios27-s9plus-exynos/blob/73d94afac6dea464832684e8f014d9f9726a8b61/README.md), [NOTICE](https://github.com/danstronics/ios27-s9plus-exynos/blob/73d94afac6dea464832684e8f014d9f9726a8b61/NOTICE), [INSTALL](https://github.com/danstronics/ios27-s9plus-exynos/blob/73d94afac6dea464832684e8f014d9f9726a8b61/INSTALL.md), [TESTING](https://github.com/danstronics/ios27-s9plus-exynos/blob/73d94afac6dea464832684e8f014d9f9726a8b61/TESTING.md), and [proprietary-file policy](https://github.com/danstronics/ios27-s9plus-exynos/blob/73d94afac6dea464832684e8f014d9f9726a8b61/docs/PROPRIETARY-FILES.md).
- GreatLTE: `GREATLTE_PROGRESS.md`, `docs/greatlte-bringup.md`,
  `.github/workflows/xnu.yml`, `tools/mkadt_greatlte.py`,
  `shim/greatlte/xnu_boot.c`, and patches `0219`–`0235`.
- The Scion S9+ guide explicitly distinguishes `star2lte` from `greatlte`:
  [INSTALL-S9PLUS.md](https://github.com/Scion-Project/scion-kernel/blob/main/docs/ios27/INSTALL-S9PLUS.md).
- The upstream behavior comes from
  [Scion XNU commit `1d68d4d`](https://github.com/Scion-Project/xnu/commit/1d68d4d47249369fdaaae949750a8960d7f9471d),
  which is the S9+ repository's pinned XNU revision.

**Stop condition:** do not port S9+ board code into GreatLTE on this evidence.
Continue the existing GreatLTE track until a current-head build applies every
board patch, then validate HFSX root and the intended userland on the Note 8.
Treat iOS 27 as a separate project milestone requiring the XNU 12377 base and
its own complete GreatLTE compatibility and device test plan.
