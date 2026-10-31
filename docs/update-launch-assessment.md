# Windows update handoff review — 2026-11-01

## RunDows

The previous result handler called `os.startfile()` and then bypassed the window's
thread guard with `QApplication.quit()`. Connecting `finished` only after checking
`isRunning()` could miss a completion signal. Other retained workers could also
still be active.

The new boundary rechecks Ed25519, SHA-256, size, application identity, version,
tag and installer filename immediately before launch. `ShellExecuteExW` uses an
absolute Unicode path, an explicit working directory, no command shell and no
extra arguments. `SEE_MASK_NOASYNC` waits for launch handoff; a process handle is
required and closed. Windows errors, including consent cancellation (1223), keep
RunDows open. There is no automatic elevation retry or security-prompt bypass.

The updater delivers results on the UI thread after joining its QThread. After
successful launch, new user operations are disabled and a timer polls `wait(0)`
for every child/retained QThread before closing the window normally. There is no
late signal connection, forced termination or direct application quit. Verified
assets are retained after successful launch because Setup may still need them;
declined/failed updates are removed as before.

This confirms Windows accepted and started Setup, not successful installation.
Actual signed Setup/UAC/SmartScreen and installed-version upgrade checks remain
manual release gates. No release, tag, installer build or publication is part of
this change.

Validation on Windows / Python 3.13: 74 updater, verification, handoff, shutdown
and hardening tests passed, including 22 new behavioral regression cases.
The complete suite was also run: 439 passed, 1 skipped, 4 subtests passed,
5 failed and 2 subprocess-output decoding warnings. Four failures are in the
unchanged driver/backup modules at `Path.resolve(strict=True)` with local
`WinError 5` access errors. The fifth is a static release-pipeline test whose
publisher source copy was blocked by automatic approval review; the publisher
was neither copied nor executed. These are recorded limitations, not a claim
that the entire suite passed. Actual Setup installation was not exercised.

Windows API references:
- [ShellExecuteExW return values and COM requirements](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shellexecuteexw)
- [SHELLEXECUTEINFOW flags and process-handle ownership](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/ns-shellapi-shellexecuteinfow)

## ParaNoya

Inspected the default `main` tree, especially
[`ailefinans.py`](https://github.com/mburakharput/ParaNoya/blob/main/ailefinans.py),
the repository file list, dependencies and installer layout. The current source
contains bank-logo refresh, but no application-update discovery, signed installer
download, verification or Setup handoff. Therefore this branch does not establish
the cause of an installed version reporting an update without starting Setup.
The affected installed version/older source would need to be matched separately.

Applicable solution: add an application-specific signed updater first, with
strict `ParaNoya-v<version>` identity, matching filenames, pinned public key,
bounded downloads, Ed25519 + SHA-256 and explicit user consent. The Win32 launch
boundary can then be reused with ParaNoya identity rules; the RunDows constants
must not be copied unchanged. Keep database writes and backup work complete
before shutdown, retain Qt workers until joined, and test a real database-backed
upgrade. No ParaNoya code or release was changed in this review.

## Öğretmen Asistanı

Inspected default `master`, especially
[`UpdateCheck.tsx`](https://github.com/mburakharput/Ogretmen-Asistani/blob/master/app/ayarlar/UpdateCheck.tsx),
[`desktop/electron/main.cjs`](https://github.com/mburakharput/Ogretmen-Asistani/blob/master/desktop/electron/main.cjs)
and `desktop/sign-legacy-compatible-release.py`.

The current UI deliberately offers a GitHub download link and says automatic
installation is not performed. It scans the first release page, selects an EXE,
and opens an external link. The current Electron main process has no installer
download/verify/launch IPC. Thus finding an update without automatically starting
Setup is consistent with this branch's implementation; it is not the same Qt
handoff bug. The legacy signing tool verifies its key against the original 1.0.0
manifest and emits Ed25519-signed manifests. Preserve that key and byte format;
the signing tool alone does not implement runtime verification.

Applicable solution: implement a constrained updater in the Electron main
process, not the web renderer. Add a narrow preload/IPC API while preserving
context isolation and sandboxing. Allow only application-specific release tags,
expected GitHub asset URLs and filenames; paginate discovery; bound downloads;
verify the pinned legacy Ed25519 key and SHA-256 again immediately before launch.
Launch an absolute EXE without a command shell, handle process `error`/`spawn`
and Windows consent failures, and quit only after successful launch and saved
work. If elevation is needed, use a launcher with explicit Windows result
reporting. Drain/stop the local server through Electron's shutdown lifecycle.
The browser-only version should continue offering a manual download.

Before any rollout, test rejected signatures, tampered installers, missing
assets, denied execution, declined consent, Unicode paths, server cleanup and an
upgrade from the affected legacy installed version. No Öğretmen Asistanı code or
release was changed in this review.
