# WebImmortalGuards — Development Progress & Resume Log

Last updated: 2026-12-02
Repository: https://github.com/Ajalvip/WebImmortalGuards
Working branch: `ci/android-apk-build-20261202`
Target: Android APK

## Purpose
This file is the durable handoff record for development. Update it after each meaningful inspection, code change, test, build, or blocker so work can resume in a later conversation even if the chat context or usage limit ends.

## User-approved scope
- Implement the agreed improvements in this repository and deliver an installable Android APK.
- Work only in this repository and on the dedicated working branch.
- Do not modify other repositories.
- Do not modify or merge into `master` without the user's explicit approval.
- Preserve existing features and behavior unless a specific change is required and documented.
- Prefer small, reviewable commits and keep this file updated.

## Requested feature scope

### A. Stabilize the existing application
- Review and improve the existing DNS, DNS-over-HTTPS, local proxy, Python integration, and Android VpnService lifecycle.
- Check socket/thread cleanup, timeout and retry behavior, DNS cache TTL/expiry, IPv4/IPv6 handling, network changes, error reporting, and resource use.
- Do not claim that the current app is a full VPN or hides the user's IP unless the implemented architecture and tests prove it.

### B. Modular multi-protocol support
Evaluate and, where technically and legally suitable, integrate independent engines for:
- WireGuard
- VLESS and VMess (through a compatible maintained engine)
- Shadowsocks
- Trojan
- Other well-maintained compatible open-source implementations only after review.

These are not all the same kind of protocol. Select the correct engine for each; do not implement protocol labels without a functioning engine. Check Android compatibility, license, upstream maintenance, security advisories, dependency health, and provenance.

### C. Open-source protocol discovery
- Discover candidate projects from official project sources and public repositories.
- Record repository, release/version, license, maintenance signals, Android compatibility, dependencies, and known security concerns.
- Never execute arbitrary code from an untrusted repository.
- Do not silently install or enable a newly discovered engine.

### D. Smart Server Discovery
- Discover public server/configuration sources only where their publication and use are permitted.
- Parse and validate candidate configurations for supported engines.
- Check source provenance, configuration validity, expiry where available, reachability, and protocol compatibility.
- Test candidates with bounded, non-invasive health checks.
- Add only candidates passing configured acceptance checks to the usable list.
- Deduplicate entries and retain last-checked time and source metadata.
- Recheck entries periodically; mark expired/unavailable entries inactive rather than presenting stale entries as working.
- Never treat reachability alone as proof that a server is trustworthy or safe.
- Do not expose credentials or private configuration values in logs or analytics.

### E. Smart Server Ranking
Proposed initial 100-point weighting (to be validated and tuned with real measurements):
- Speed: 25
- Stability: 25
- Latency: 20
- Connection success rate: 15
- Source trust/provenance: 10
- Measurement freshness: 5

Use only measured values; show "unknown/not measured" where data is missing. Do not invent throughput or location. Explain the score and allow sorting/filtering by protocol, status, latency, and score. A server that fails required safety or validity checks must not become selectable merely because its score is high.

### F. User interface and monitoring
- Add protocol and server management without disrupting existing screens.
- Show real connection state, selected engine, selected server, last test time, measured latency/speed when available, and actionable errors.
- Provide manual refresh/test controls and sensible background rechecks.
- Obtain explicit user consent before connecting to public servers or switching active connection settings.

## Baseline facts confirmed so far
- The working branch is `ci/android-apk-build-20261202`.
- The project uses Kotlin, Jetpack Compose, and Chaquopy/Python.
- `app/build.gradle` currently specifies compileSdk 33, minSdk 29, targetSdk 33, Python 3.8, and dependencies including dnspython and requests.
- The Android manifest declares INTERNET, FOREGROUND_SERVICE, a launcher activity, and a VpnService.
- The README describes the current app as an experimental DNS-manipulation protection tool, explicitly says it is not a VPN and does not hide the IP address.
- These are initial file-level observations, not proof of runtime behavior.

## Work log
### 2026-12-02 — Initial handoff record
- Confirmed the user's request to implement the agreed features and produce an Android APK.
- Inspected `README.md`, `app/build.gradle`, and `app/src/main/AndroidManifest.xml` on the working branch.
- No application source code has been changed as part of this initial inspection.
- Created this progress file so later sessions can resume from a durable record.

## Next actions
1. Inventory the full repository tree and identify the actual Kotlin/Python source files, tests, Gradle wrapper, CI workflow, and current build outputs.
2. Read the complete implementation of MainActivity, ViewModels, VpnService, proxy adapter, Python entry points, and networking configuration.
3. Establish a baseline build and test result before changing application code.
4. Write a prioritized issue list with file paths and evidence.
5. Fix the highest-risk existing lifecycle/networking defects in small commits.
6. Evaluate protocol engines and their licenses/Android integration before selecting dependencies.
7. Implement protocol management, server discovery, health checks, and ranking incrementally.
8. Add unit/integration tests and run CI.
9. Build a debug APK first; verify artifact, package/application ID, minimum Android version, and installability. Prepare a release build only when signing requirements are resolved.
10. Update this file after every stage with commit SHAs, changed files, test commands/results, APK artifact links, and remaining blockers.

## Resume instructions
When continuing this project in a future conversation:
1. Read this file first from the working branch.
2. Check the latest commit and compare the working branch against `master`.
3. Inspect the current worktree/repository state rather than assuming the previous session completed its last action.
4. Continue from the first incomplete item in "Next actions".
5. Update this file before ending the session.
6. Never claim a build, test, code change, or APK delivery succeeded unless the relevant tool/build result confirms it.

## Current status
- Progress tracking: initialized.
- Source changes: not yet started.
- Baseline build: not yet verified in this session.
- Tests: not yet run in this session.
- APK for the new feature set: not yet built.


### 2026-12-02 — Source inventory and first-pass review
- Enumerated the repository tree on the working branch.
- Confirmed the application source layout: `MainActivity.kt`, `MainViewModel.kt`, `VpnService.kt`, `VpnAdapter.kt`, `VpnController.kt`, `AppCore.kt`, `Chayi.kt`, and `smlwb.py`.
- First-pass issues requiring verification/fixes:
  - `VpnService.startVpn()` calls `exitProcess(0)` on any startup exception, which can terminate the entire app process instead of reporting/recovering from a service error.
  - `VpnAdapter.stop()` cancels a coroutine and clears references, but the Python `main()` call is blocking; coroutine cancellation alone may not stop Python threads or listening sockets.
  - The Python proxy uses an unbounded accept loop and daemon worker threads without a coordinated shutdown mechanism.
  - DNS cache entries are stored without TTL/expiry metadata.
  - DNS resolution currently requests A records only; IPv6/AAAA behavior is not implemented in the inspected resolver path.
  - `requests.get()` in the DoH query path has no explicit request timeout in the inspected code.
  - HTTP CONNECT parsing and socket cleanup paths need more robust validation and tests.
- These are code-review findings from the inspected source; runtime impact still needs baseline tests.
- No application source files have been modified yet. The only repository change so far is this progress log.

## Current status (updated)
- Progress tracking: committed.
- Repository inventory: completed for the current tree.
- First-pass source review: started; key networking/service risks recorded above.
- Source changes: not yet started.
- Baseline build/tests: not yet verified.
- APK for the new feature set: not yet built.

## Immediate next actions
1. Inspect the remainder of `smlwb.py`, settings, resources, and CI workflow.
2. Verify the working branch and compare it with `master`.
3. Establish a clean baseline Android build and test result using the repository workflow.
4. Implement service lifecycle and Python shutdown in a coordinated, testable way before adding new protocol engines.


### 2026-12-02 — CI and branch baseline review
- Read `.github/workflows/android-apk-build.yml`: it builds `assembleDebug` on pushes to the working branch or manual dispatch and uploads the debug APK as a 30-day artifact.
- Compared `ci/android-apk-build-20261202` against `master`: working branch is 4 commits ahead and 0 behind at the time of comparison. The reported diff from master contains the branch-specific Android build workflow and this progress log; no application source files differ from master at this checkpoint.
- Additional Python review findings:
  - `ThreadedServer.listen()` has no stop event or coordinated socket close; shutdown needs an explicit lifecycle path.
  - `send_data_in_fragment()` assumes the payload is long enough for `random.sample(range(1, l_data - 1), num_fragment - 1)`; short payloads can fail.
  - The upstream/downstream handlers close sockets in broad exception paths but need coordinated half-close and cleanup behavior.
- CI workflow is configured, but a successful baseline build for the current latest commit has not yet been verified.

### 2026-12-02 — Product name and Android application ID updated
- User requested the visible app name **سیلانگارد (SilanGuard)** and exact Android application ID **`ir.silan.guard.guard`**.
- Updated `app/build.gradle` applicationId to `ir.silan.guard.guard`. Kept the Kotlin `namespace` and source package `dev.mahdisml.webimmortalguards` unchanged intentionally to avoid a broad package/import/resource migration; Android's application ID is independent from the source namespace.
- Updated `Strings.kt`: app name, greeting description, home image description, package constant, and service action identifiers.
- Updated Android launcher label in `app/src/main/res/values/strings.xml` to **سیلانگارد**.
- Updated the instrumentation test to expect `ir.silan.guard.guard`.
- Updated README branding and package references.
- Commits for this change are on the working branch only. No changes were made to `master`.
- Build and tests for the renamed application are not yet confirmed. The current GitHub Actions run must be checked; if the rename commit has no run, trigger or push a follow-up documentation update to start CI.
- Important compatibility note: changing applicationId means Android treats this as a different installed app from the old package ID. Existing app data and update continuity from the old package will not automatically carry over.
- Before APK delivery, verify manifest merger/package identity, build, tests, installability, and update behavior. Do not describe an APK as ready until a successful artifact is confirmed.

## Resume next
1. Verify latest branch head and CI run for the latest commit.
2. Fix any build/test errors caused by the identity change.
3. Check whether any remaining hard-coded old application ID references affect runtime or docs.
4. Continue the networking/service lifecycle fixes from the earlier review.


### 2026-12-02 — Phase 1: networking and service lifecycle hardening
- Updated `app/src/main/python/smlwb.py`:
  - Added a stop event, tracked active client/backend sockets, and synchronized socket registration/removal.
  - Added a controlled server shutdown path that closes the listening socket, active connections, and the DoH requests session.
  - Added explicit connect/read timeouts to DoH HTTP requests.
  - Made fragmentation safe for short payloads instead of requesting more random split points than the payload can contain.
  - Added an explicit reset operation so a new engine start can clear an old stop state without erasing a stop signal during startup.
- Updated `VpnAdapter.kt`:
  - Added a persistent supervised IO scope.
  - Added synchronized start/stop state and a generation guard to prevent stale coroutine cleanup from clearing a newer engine instance.
  - Requests Python module shutdown before cancelling the job.
  - Logs engine failures rather than recursively calling stop from inside the worker.
- Updated `VpnService.kt`:
  - Removed process-wide `exitProcess(0)` on startup failure.
  - Handles explicit start/stop actions and returns `START_NOT_STICKY`.
  - Treats a null result from `Builder.establish()` as a startup failure and releases service resources.
  - Clears the stored VPN interface reference before closing it.
- Changed files in this phase:
  - `app/src/main/python/smlwb.py`
  - `app/src/main/java/dev/mahdisml/webimmortalguards/net/VpnAdapter.kt`
  - `app/src/main/java/dev/mahdisml/webimmortalguards/net/VpnService.kt`
- Commits in this phase:
  - `ab204eae9183c89efe4f408a191314da8378c83e`
  - `21316fc6896433e27c11d68811b6161844963683`
  - `a78de7801fc793669d04ab2e194d80009c7ba85a`
  - `381380ec3295e6b6d881284847690010d3b13a87`
  - `35fb98e8b235adba3a0fe079c33e2c92e4815233`
  - `b08b36712ab32592b9b14e735eaee4635201a26f`
  - `3d124490fafca6a2a0eaf3a674c941b5d55a09b2`
  - `9056840c3ec93741e3ba2863101cb6aedec32cda`
  - `f970cac2034ddf95e57385560c732104660a0579`
- Verification status: these changes have been committed to the working branch. Compilation, automated tests, runtime stop/restart behavior, and real-device connectivity have not yet been verified. Do not treat this phase as complete until CI and targeted tests pass.
- Known remaining work:
  1. Review and harden proxy request parsing and connection teardown further.
  2. Add Python unit tests for short payload fragmentation, DoH timeout handling, and server stop/restart.
  3. Verify Android build and instrumentation test with the new application ID.
  4. Add DNS cache TTL and IPv6/AAAA handling.
  5. Evaluate and integrate real protocol engines after license/security/Android compatibility review.
  6. Implement consent-based server discovery, validation, health checks, and measured ranking.

## Current project status
- Product identity: SilanGuard / `ir.silan.guard.guard`.
- Working branch: `ci/android-apk-build-20261202`.
- Phase 1 source changes: committed; verification pending.
- Multi-protocol engines: not yet implemented.
- Smart server discovery/ranking: not yet implemented.
- New feature-set APK: not yet built or verified.


### 2026-12-02 — Phase 1 follow-up: DNS cache expiry
- Updated `app/src/main/python/smlwb.py` to store DNS cache entries with monotonic-clock expiry derived from the DNS answer RRset TTL.
- Expired cache entries are removed before lookup; the cache is guarded by a lock for concurrent proxy workers.
- Commit: `a3d2f1cc81555a60fd54c3b268b94107e66705c7`.
- Current DNS scope remains A-record only. AAAA/IPv6 resolution and dual-stack behavior remain outstanding.
- This code change is committed; unit tests and runtime verification are still pending.


### 2026-12-02 — VPN service lifecycle follow-up
- Re-read the current service, adapter, controller, manifest, and UI state code before editing.
- Confirmed a concrete lifecycle flaw: the previous service called `startVpn()` from `onCreate()`, before inspecting the requested action. A stop command could therefore cause a startup attempt first.
- Reworked `VpnService.kt` so:
  - `onCreate()` does not implicitly start the tunnel.
  - Only the explicit `start_action` starts the VPN; `stop_action` stops and releases it; unknown/null actions do not start it.
  - Start is idempotent while an interface is established or startup is in progress.
  - VPN permission is checked before attempting establishment.
  - Foreground notification is ongoing and established before interface setup.
  - A null result from `Builder.establish()` is treated as a real startup failure.
  - The interface is established before starting the Python proxy adapter, avoiding a proxy worker being started when interface establishment itself fails.
  - Startup failures release the interface, stop the adapter, remove foreground state, and stop this service instance without terminating the application process.
  - `onDestroy()` releases the service resources.
- Commit: `d588e81df4edb8863c963ecf19c25f8f66260b01`.
- The new service source has been fetched back from GitHub to confirm the committed contents.
- Verification is pending: CI has not yet reported a run for this exact commit. Previous successful runs cover earlier commits, not this latest service revision.
- Follow-up test needs: rapid repeated start/stop commands, stop during startup, revoked VPN permission, null establish result, Python engine startup failure, and service destruction. Device-level tests are still required.


### 2026-12-02 — APK installation issue investigation and delivery hardening
- User reported Android installer says the downloaded app file is invalid/unusable.
- Inspected the latest successful GitHub Actions run at the time of diagnosis:
  - Run: 46905388081
  - Commit: 2ad13e87dedcc548fbc66919c6ee318d67792f42
  - Artifact: 15618486878
  - The Actions artifact is a ZIP archive; its single payload is `app-debug.apk` (63,418,242 bytes). The ZIP archive itself passed `unzip -t`.
  - Extracted APK is recognized as an Android package, contains AndroidManifest.xml, DEX files and ARM native libraries, and its APK Signing Block contains v2 and v3 signature scheme IDs. A full cryptographic signature verification and device installation test had not yet been run in the local inspection environment.
- Important delivery clarification: the Actions artifact download endpoint returns a ZIP, not a standalone APK. This can cause confusion if the ZIP itself is selected for installation.
- Updated build workflow to run a clean build and explicitly verify application ID, zip alignment, and APK signature with Android SDK build-tools before publishing.
- Workflow now also uploads the APK artifact with a clear name and publishes the standalone APK as a prerelease asset, so the user can download the actual `.apk` file directly.
- Scope remains limited to this repository and the dedicated branch; `master` and other repositories are not modified.
- Verification of this workflow change and the new direct APK asset is pending the next GitHub Actions run.


### 2026-12-02 — Phase 1 follow-up: CONNECT validation and Python unit-test gate
- Hardened `app/src/main/python/smlwb.py` HTTP CONNECT parsing:
  - Parses the first request line as ASCII bytes rather than converting the entire byte payload with `str()`.
  - Requires the CONNECT method, a valid HTTP version token, a non-empty host, and a numeric TCP port in range 1–65535.
  - Rejects malformed authorities, user-info syntax, and IPv6 literals for now because the current upstream socket is IPv4-only.
  - Returns an HTTP 400 response and closes the client socket for malformed CONNECT requests.
  - Handles an empty client read without attempting to parse it.
- Added `app/src/test/python/test_smlwb.py` with unit tests for valid domain/IPv4 authorities, invalid methods, missing/non-numeric/out-of-range ports, unsupported IPv6 literals, and short/empty fragmentation payloads.
- Updated `.github/workflows/android-apk-build.yml` to install Python test dependencies and run the Python unit-test suite before the Android APK build.
- Commits (working branch only):
  - `e12b2d7804bbba53bbaab47c68152a8311983ed8` — initial CONNECT parser hardening.
  - `7927b3716d003dbe2a3b50ca5c410722a3b4bf1e` — add Python unit tests.
  - `c19ba7d4f9353f08b1699b58585ea71fe4be826b` — add Python test step to CI.
  - `6831c3b8e825ab1afce77e6442ada03a9b6e7569` — correct CRLF parsing in CONNECT parser.
  - `84b623a7732504e973ff5a5023a6ba8f39057f5b` — correct test import path and request framing.
  - `c0817ee764db24e39a06ac08886c8b2ceadc1c04` — finalize parser CRLF delimiter.
  - `1ddf8465b176484f17ab6810037114d5c32ceac5` — finalize test CRLF request bytes.
- Latest CI run for the current source/test head: `46912916459`; at the time of this log update it is still running through Android NDK setup. Python unit-test result, Android build, APK verification, and release upload are therefore pending.
- The CONNECT parser explicitly does not add a new tunnel protocol or IPv6 support; it validates the existing IPv4 proxy request format only.

## Updated immediate next actions
1. Confirm CI run `46912916459` completes and inspect the Python unit-test step before trusting the parser change.
2. If tests fail, fix the failure and rerun CI; do not publish the build as verified.
3. Add focused tests for DNS cache TTL and DoH timeout behavior.
4. Review the current DNS/proxy architecture for actual IPv6 support requirements before implementing AAAA; the current outbound socket is IPv4-only.
5. Continue service lifecycle tests and evaluate maintained protocol engines only after the current proxy test gate is green.


### 2026-12-02 — CI verification completed: CONNECT validation gate
- Latest branch head: `bcc31cafc09a63302809988d5804a452f79c1448`.
- GitHub Actions run `46913097670` (run #35) completed with conclusion `success`.
- Confirmed successful workflow steps:
  - Python setup and `Run Python proxy unit tests`.
  - Clean Android debug APK build.
  - Application ID, zip alignment, and APK signature verification.
  - Direct APK artifact upload and prerelease publication.
- Artifact: `SilanGuard-debug-apk`, artifact ID `15624671400`, SHA-256 `caeb1479669defd2007c200a252fe30b4493a6a97d58f10069171a5db22d8b05`, expires 2027-01-01.
- Direct APK release: `silangard-debug-35`; asset `app-debug.apk`, 63,422,326 bytes, SHA-256 `9788bdf5890519e7ce4d90fee94569a56e4cfda1d1db73942682e1b82a1bc390`.
- Download URL: https://github.com/Ajalvip/WebImmortalGuards/releases/download/silangard-debug-35/app-debug.apk
- Branch comparison confirms working branch is 35 commits ahead of `master`, 0 commits behind; `master` head remains `ccb44b803b534e15be551ad0304406d6f7768573`.
- The earlier run `46912868689` failed on the domain test because of a CRLF framing issue. The corrected current head passed the Python test step and all subsequent workflow steps. The failure was not ignored; the corrected run is the verified result.
- This confirms CI build and static package/signature checks only. It does not constitute on-device runtime verification of all proxy behavior or production readiness.

## Updated immediate next actions
1. Add deterministic tests for DNS cache TTL, including expiry and cache refresh behavior.
2. Add tests for DoH timeout/error handling using mocked requests; do not make real external network calls in unit tests.
3. Review Android service lifecycle and proxy shutdown behavior under repeated start/stop.
4. Evaluate maintained protocol engines and their licensing, Android compatibility, security posture, and actual integration requirements before adding any protocol selector or server list.
5. Keep all work on `ci/android-apk-build-20261202`; do not merge to `master` without explicit approval.


### 2026-12-02 — Foreground VPN service persistence fix
- User reported that enabling the connection and leaving the app caused the connection to stop.
- Reviewed the current Android service, adapter, controller, manifest, and UI call path.
- Confirmed the service returned `START_NOT_STICKY`, so Android was not asked to recreate it after an unexpected service-process death. The service also did not persist the user's requested connection state.
- Updated `app/src/main/java/dev/mahdisml/webimmortalguards/net/VpnService.kt`:
  - Changed successful start handling to return `START_STICKY`.
  - On a null restart intent, restore the VPN only if the user had explicitly requested the connection.
  - Persist the requested state in private app preferences before tunnel setup, using a synchronous commit to reduce the chance of losing the intent during abrupt process death.
  - Clear the requested state on explicit disconnect and startup failure.
  - Preserve the requested state in `onDestroy()` so a system-driven recreation can restore it.
  - Added `onTaskRemoved()` logging and deliberately does not stop the foreground service when the app is removed from Recents.
- Commits:
  - `cfae3c0bfd6d7ee2ab408c961cdba40f4753bf68` — sticky foreground service and persisted connection request.
  - `db1168e16ef0f7d39e77780e423ae216ae920d69` — persist start intent before tunnel setup.
- Important limits: Android force-stop, user force-stop from system settings, VPN permission revocation, OEM battery/task-killer policies, or a device reboot are not guaranteed to preserve an active VPN. This patch targets ordinary app-task dismissal and Android-managed service-process recreation; it does not claim reboot persistence.
- Verification pending: inspect CI compile/package results, then test on a physical Android device by enabling the service, leaving the app/clearing it from Recents, and confirming the ongoing VPN notification and connectivity remain. Also test explicit disconnect to ensure the service does not restart.
- Do not claim the issue is fully resolved until device-level verification is reported.

## Updated immediate next actions
1. Confirm the latest GitHub Actions run builds the sticky-service change and passes Python tests and APK verification.
2. Ask the user to test ordinary app exit and Recents swipe on their Android device; capture exact behavior if it still disconnects.
3. Add a focused Android service lifecycle test where feasible, including null-intent sticky recreation and explicit stop.
4. Continue DNS cache TTL and DoH timeout tests after this lifecycle fix is validated.


### 2026-12-02 — User-reported disconnect persists; versioned APK and stable signing policy
- User confirmed that the VPN-like connection still starts and then disconnects. Release 39 must not be described as a verified fix. The issue remains open and requires device-specific diagnostics; CI success alone cannot establish that the foreground service and local proxy remain alive on the user's phone.
- Rechecked the release signing identity from GitHub Actions logs:
  - Build 35 certificate SHA-256: `26ad5288580aef22942cc5f482da317bfa6166eefc3e382666ccc21b4ddc3d8e`.
  - Build 39 certificate SHA-256: `7cfc0fe4f32b9064d4e54059d179865c6f7b70a183a70f6bf0f0a02303a3801e`.
  - The certificates differ, confirming that the previous hosted-runner debug signing identity was not stable across builds.
  - The private key used for build 39 was not preserved as a repository artifact; the APK certificate alone cannot be used to recover its private key. A first installation with a newly established stable signing key will therefore require a one-time uninstall/reinstall if the device currently has build 39 installed. After that migration, all future builds must reuse exactly the same private key.
- Updated `app/build.gradle`:
  - Bumped Android `versionCode` to 40 and `versionName` to `1.0.40`.
  - Added an explicit stable signing configuration driven by environment variables. CI will sign debug and release builds with the same stable key when configured; local debug builds retain the normal debug key if no stable key is provided.
- Updated `Strings.kt` displayed version constants to 40 / 1.0.40.
- Updated `.github/workflows/android-apk-build.yml`:
  - Requires repository Actions secrets `SILANGUARD_KEYSTORE_BASE64`, `SILANGUARD_KEYSTORE_PASSWORD`, `SILANGUARD_KEY_ALIAS`, and `SILANGUARD_KEY_PASSWORD`.
  - Decodes the keystore only into the ephemeral runner temp directory; no private key is committed.
  - Verifies package ID, versionCode/versionName, alignment, and APK signature.
  - Publishes a version-tagged APK filename: `SilanGuard-v1.0.40-build<run-number>.apk`.
  - The build intentionally fails before APK publication if the stable signing secrets are absent. This prevents silently publishing another APK that cannot update the installed app.
- Changes were made only on `ci/android-apk-build-20261202`. `master` remains at `ccb44b803b534e15be551ad0304406d6f7768573`.
- Current branch head at this checkpoint: `e531484e300b6cb2b46a60d185a56d0b2abd64d8`.
- CI runs triggered by the three file commits are still in progress at the time of this log update. A successful signed distributable APK is not yet available because the stable signing secrets have not been confirmed/configured.
- Next required action from the repository owner: create one long-lived Android signing keystore and add the four secrets above in GitHub repository Settings → Secrets and variables → Actions. Keep a secure offline backup of the keystore and passwords; never commit them.
- Next connection-debug action: obtain Android device model/version and a short logcat capture around the disconnect. Specifically inspect SilanGuard/VpnService/Python proxy exceptions and whether the ongoing VPN notification disappears at the same moment. Do not claim the disconnect is fixed until a physical-device retest confirms it.

## Updated immediate next actions
1. Configure the persistent signing keystore secrets; then inspect CI run and publish the versioned APK.
2. Resolve the connection drop using device-specific service/proxy logs; distinguish notification/service death from proxy listener or upstream DNS/connect failures.
3. Add a service-health signal so the UI distinguishes Android VPN interface establishment from Python proxy readiness and ongoing health.
4. Continue DNS cache/DoH tests and evaluate protocol engines only after the current networking lifecycle is reliable.
5. Keep all work on `ci/android-apk-build-20261202`; do not merge to `master` without explicit approval.


### 2026-12-02 — APK size optimization plan implemented; repository privacy/signing setup blocked by permissions
- User requested smaller APKs without losing features, private repository visibility, and a persistent signing key.
- Confirmed repository metadata currently reports `visibility: public`. The available GitHub connection can read repository metadata and files but does not expose a repository-visibility mutation or Actions-secret write operation. No privacy change or secret write was performed.
- Security decision: do not commit a signing keystore or its password to the repository, even if the repository becomes private. A private repository is still accessible to collaborators and CI workflows; the keystore should be stored as GitHub Actions Secrets, with an offline backup controlled by the owner.
- Implemented APK-size optimization on the working branch:
  - Bumped version to `1.0.41` / `versionCode 41`.
  - Configured four ABI-specific APK outputs: `armeabi-v7a`, `arm64-v8a`, `x86`, and `x86_64`.
  - Disabled the universal APK so each distributable contains native/Python runtime libraries for only its target CPU architecture.
  - Retained all four supported ABIs; no architecture was removed from the app configuration.
  - Release build already uses R8 code shrinking and Android resource shrinking. The workflow now builds the optimized `release` variant rather than publishing an unshrunk debug APK.
  - Workflow verifies package ID, version, zip alignment, APK signature, SHA-256, and prints each ABI APK size before upload/release.
  - Artifact and release asset names include app version, ABI, and CI run number.
- Expected impact: each device downloads only the matching ABI payload. This reduces per-device download size without deliberately removing app features. Actual size savings and runtime correctness remain unverified until the build completes and each relevant ABI is tested.
- Stable signing still requires owner-configured Actions secrets: `SILANGUARD_KEYSTORE_BASE64`, `SILANGUARD_KEYSTORE_PASSWORD`, `SILANGUARD_KEY_ALIAS`, `SILANGUARD_KEY_PASSWORD`. The workflow deliberately refuses to publish without them. The current fresh signing key will require a one-time uninstall/reinstall if the device has an APK signed by the previous ephemeral debug key; later updates will reuse the stable key.
- Changes were made only on `ci/android-apk-build-20261202`; `master` was not modified.
- Repository owner actions required:
  1. Change repository visibility in GitHub Settings → General → Danger Zone → Change visibility → Private.
  2. Create and retain a secure offline backup of the release keystore, then add the four values as repository Actions secrets. Never paste passwords or upload the private key into chat or commit it to Git.
- Next: inspect the CI result, compare ABI APK sizes with the previous 63 MB universal debug APK, and run device smoke tests on arm64/armeabi-v7a before claiming no runtime impact.

## Updated immediate next actions
1. Owner changes repository visibility to Private and configures the stable signing Actions secrets.
2. Verify the v1.0.41 four-ABI optimized Release build and publish only after signing/verification succeeds.
3. Compare measured APK sizes and perform on-device install, update, startup, VPN service, DNS/DoH, and disconnect tests.
4. Continue diagnosing the reported connection drop independently; APK size work does not resolve that issue.
5. Keep all work on `ci/android-apk-build-20261202`; do not merge to `master` without explicit approval.


### 2026-12-03 — Phase 1, update 1: DNS cache and DoH timeout regression coverage
- Rechecked the working branch head before editing: `a997a29c508517321bb4a3fbfaca90decff09474`. The repository default/master branch was not changed.
- Refactored the existing DNS cache lookup/store into small synchronized helpers without changing the existing TTL policy (monotonic expiry and a one-second minimum TTL).
- Added deterministic Python tests for cache hits before expiry, stale-entry removal at expiry, and the minimum TTL.
- Added a mocked DNS-over-HTTPS timeout test that verifies the existing bounded connect/read timeout tuple and graceful `None` result. No external DNS/network request is made by this test.
- Bumped app version to `1.0.42` / versionCode `42`.
- Updated CI so every branch update runs Python tests, Android unit tests, and builds/verifies four ABI-specific debug APKs even when the persistent signing key is not configured. Signed optimized release APKs are built and published only when the four persistent signing secrets are present. This keeps a testable APK build available per update without pretending an ephemeral debug signature is suitable for seamless app updates.
- Existing Compose screens, menu layout, app identity, Python dependencies, supported ABIs, and user-facing behavior were not intentionally changed in this update.
- Verification status at commit time: pending the GitHub Actions run for this exact commit. No APK is considered built or tested until that run completes successfully.
- Remaining Phase 1 work: verify CI; continue service lifecycle diagnostics and device-level disconnect testing; evaluate IPv6/AAAA support before changing the IPv4-only outbound socket design.
- Next implementation slice: after CI passes, add focused tests for DNS response parsing/error cases and inspect a maintainable way to expose service/proxy health without changing the existing screen structure.


### 2026-12-03 — Build 48 failure analysis and correction
- Checked GitHub Actions run 48 for commit `e031020b0a0bb016c0265f6750a9fd55b043cdba`.
- Python unit tests passed (12/12); Android Gradle configuration failed before compilation because the same ABI list was configured in both `defaultConfig.ndk.abiFilters` and `splits.abi`.
- Removed the redundant `ndk.abiFilters` declaration. ABI targeting remains defined by the existing four-way `splits.abi` block, so the intended four architecture-specific APK outputs remain.
- No UI, menu, application behavior, Python dependencies, or supported ABI targets intentionally changed.
- Next: rerun CI on this correction; verify all four debug APKs, metadata, alignment and signatures. Signed release still depends on owner-configured persistent keystore secrets.


### 2026-12-03 — Build 49 failure analysis and Chaquopy-compatible ABI correction
- Inspected failed GitHub Actions run 49 (`47086956401`) for commit `4db1dc733ada27524be2d5bae1a7848ad349de44`.
- All 12 Python unit tests passed. Gradle configuration then failed because Chaquopy explicitly requires `defaultConfig.ndk.abiFilters`; removing that setting to avoid the Android ABI-splits conflict exposed the Chaquopy requirement.
- Corrected the configuration by restoring the four supported ABI filters under `defaultConfig.ndk` and removing the incompatible Android ABI-splits block. The build now targets the same four architectures in one universal APK. This prioritizes a valid Chaquopy build; per-ABI APK size optimization is deferred because the current Chaquopy/AGP configuration does not permit combining its required ABI filters with the existing splits.
- Bumped app version to `1.0.43` / versionCode `43`.
- Updated CI naming, APK count checks, metadata verification and artifact/release paths to expect one universal APK rather than four ABI-split APKs.
- No Compose UI, menus, screens, application ID, Python proxy behavior, or supported ABI list was intentionally changed.
- Verification is pending for the new commit. No APK is considered built until the new GitHub Actions run succeeds and its artifact is verified.
- All changes remain on `ci/android-apk-build-20261202`; `master` remains untouched.


### 2026-12-03 — Standalone APK download asset
- Added a GitHub Release publishing step for the already-verified universal debug APK on every successful branch build, alongside the normal Actions artifact ZIP.
- Each build receives a unique prerelease tag and a direct `.apk` asset URL; the debug build remains clearly distinguished from a stable, persistently signed release.
- No app source, Compose UI, menus, application ID, supported ABIs, or runtime behavior changed.
- The workflow update is on `ci/android-apk-build-20261202` only. A direct download URL must not be shared until the new run succeeds and the release asset is confirmed to exist.


### 2026-12-03 — Phase 1, update 2: validate DNS-over-HTTPS responses
- Added validation before accepting or caching DNS-over-HTTPS replies: transaction ID, DNS response flag, NOERROR response code, echoed question, and A-record owner name must match the query.
- Cache insertion now uses the TTL from the validated matching A RRset only. Invalid or unsuccessful replies are not cached.
- Added six deterministic tests for a valid IPv4 answer/TTL and rejection of mismatched transaction ID, mismatched question, NXDOMAIN, missing response flag, and unrelated answer name.
- Corrected displayed version constants (previously 1.0.42 while Gradle built 1.0.43); bumped to 1.0.44 / versionCode 44 and synchronized CI APK names and metadata checks.
- Commits: DNS helper `5ebca6a756e0b03f565c15f88f531dede246a1f2`; DNS validation integration `9f226b8c9a41052b58f98a0482f0d9b507205cba`; tests `4144e0fc50aef6d9b2a45c34a80fe188ffacef53`; Gradle version `d67e1708bc489d9292ec27e6315af1fb3eefba0d`; displayed version `38a48137473b64f026ec252193b8b78ef8caa193`; workflow `62136a388a5feb178bf3b89db1799d12cb32e162`.
- No Compose screens, menus, navigation, application ID, supported ABIs, or protocol claims changed.
- CI build and tests are pending for the latest commit. No APK is considered ready until the exact head's workflow passes and the standalone APK asset is confirmed.
- The reported long-running connection drop remains a separate open device-level issue.
- All changes remain on `ci/android-apk-build-20261202`; `master` was not modified.


### 2026-12-03 — Phase 1, updates 3 and 4: DoH media validation and proxy error cleanup
- Update 3: added a focused DNS-over-HTTPS media-type validator. It accepts the standard `application/dns-message` media type case-insensitively and with legal parameters/whitespace, while rejecting missing or unrelated content types.
- Added deterministic tests for valid media-type variants and invalid/missing values; no external DNS requests are used.
- Update 4: hardened the upstream CONNECT failure path so a disconnected client or failed attempt to send HTTP 502 cannot bypass cleanup. Both client and upstream sockets are closed and removed from the tracked-socket registry in a `finally` block.
- Added a mocked regression test covering DNS resolution failure followed by a client-side broken pipe; it asserts that no upstream connect is attempted and both sockets are cleaned up. Corrected the test request framing to use actual CRLF bytes.
- Bumped app version to `1.0.45` / versionCode `45`; synchronized Gradle, displayed version constants, and CI APK/release naming and metadata checks.
- No Compose screens, menus, navigation, application ID, supported ABIs, or protocol claims were changed.
- Changes are committed on the working branch. Verification is pending the workflow run for the final branch head; no v1.0.45 APK is claimed yet.
- The user-reported long-running connection drop remains open and still requires a physical-device retest with service/proxy logs.
- All changes remain on `ci/android-apk-build-20261202`; `master` remains untouched.


### 2026-12-03 — Fix Build 71 Python syntax error
- Inspected failed Build 71 logs and the exact test source. The new socket-cleanup regression test used two backslashes for a Python continued `with` statement, causing a SyntaxError before tests could run.
- Replaced the malformed continuation with one valid line-continuation backslash. No runtime source, UI, menus, navigation, application identity, or supported ABI configuration changed.
- Fix commit: `ff7de416bb44441b6faf7cc9f5a784940aa6e7b4`.
- A fresh CI run is expected from this branch commit. APK readiness remains unconfirmed until Python tests, Gradle build, APK verification, and artifact/release publication complete successfully.


### 2026-12-03 — Three-stage update: proxy readiness, measured server ranking, and engine scope
- Rechecked the latest verified base before this update: branch head `ab30842263d50df2bfe23038852ad510902d81bc`; Build 73 completed successfully on that exact head and published a universal debug APK. The working branch was 73 commits ahead of `master`, 0 behind; master remained `ccb44b803b534e15be551ad0304406d6f7768573`.
- Stage 1 — actual local proxy readiness:
  - Added a Python readiness event that is set only after the local TCP listener successfully enters listen state and cleared on shutdown/reset.
  - Added `is_ready()` and three tests for not-ready, ready, and stopped states.
  - Android adapter now queries Python readiness instead of treating an active coroutine/module reference as proof of a working listener.
  - Android service records a separate `connection_ready` preference and polls readiness for up to 10 seconds after interface setup. It reports connected only after both the Android interface and local proxy are ready; it stops and clears the requested state if the proxy never becomes ready.
  - `VpnController.isOn()` now reads this readiness state instead of inferring connection state from the presence of any notification.
- Stage 2 — measured-only server ranking foundation:
  - Added `app/src/main/python/server_ranking.py` with the agreed weighting: speed 25, stability 25, latency 20, connection success 15, source trust 10, freshness 5.
  - Scores use only supplied measurements; missing values remain unknown and are omitted from the weighted denominator. Freshness decays over 24 hours. Invalid negative measurements and out-of-range percentages are rejected.
  - Added five unit tests. This is a ranking primitive only; no public server discovery, automatic connection, or server switching is enabled.
- Stage 3 — protocol/engine scope review:
  - Added `NETWORK_ENGINE_SCOPE.md` documenting why general-purpose tunnel engines and public proxy-node feeds are not being added to a DNS-protection app before the existing disconnect issue is resolved and product scope is confirmed.
  - The safe next boundary is explicitly limited to documented DoH resolver discovery, validated DNS replies, provenance, measurements, and user consent. No protocol selector or new tunneling engine was added.
- Bumped app version to `1.0.46` / versionCode `46` and synchronized Gradle, displayed version constants, and CI artifact/release names.
- No Compose screens, menus, navigation, layout, application ID, supported ABIs, or current protocol behavior were changed.
- Commits for this update:
  - `1c87c217df8827ca5ae5ac3dbed5048b1a09fb54` — Python proxy readiness state.
  - `19e5604a2337ba4967bd79d28a104947dadeaa3a` — proxy readiness tests.
  - `7835bdd8dc761c14b482bc14a1bb846c99b5bb52` — Android adapter readiness query.
  - `a8980f0c92c0c7b3337e184ddd151a4415d2bb25` — bounded service readiness check and status persistence.
  - `58e77b822a69747e77b6e908491566e90b29553c` — report readiness rather than notification presence.
  - `a23c73ab55ba48486c6c691ba1487a9ce656f487` — measured-only server ranking.
  - `d4e7d17460151491e8375d51d9bea31615a2030c` — ranking tests.
  - `63960b8e7afcdc5c1c7d23dde3ac409367912d10` — displayed version 1.0.46.
  - `44c310b7e6418d727feb78985c5e29b7fe12437f` — Android version 1.0.46.
  - `825a4d56d20a7b3c088e79c89affa266ce402d0b` — CI version/name synchronization.
  - `f8c498fd491b65850febca4cbacd24a11c84e7ef` — network engine scope decision.
- Verification status: pending the GitHub Actions run for the final branch head after this progress-log update. The new Python tests, Android unit tests, Gradle build, APK metadata/signature checks, and standalone APK publication must all pass before v1.0.46 is called build-ready.
- Device limitation: readiness telemetry can detect that the local proxy listener never becomes ready, but it does not prove sustained internet connectivity or resolve the previously reported delayed disconnect. Real-device tests are still required.
- Signing limitation unchanged: persistent release signing secrets have not been verified/configured; expect a debug APK only unless the workflow confirms otherwise.
- All changes remain on `ci/android-apk-build-20261202`; `master` has not been modified.

## Updated immediate next actions
1. Check the latest CI run for the exact final branch head and fix any failures before sharing an APK.
2. On a physical Android device, test startup, wait for the UI's ready state, leave the app/clear it from Recents, and observe whether the VPN notification and connectivity remain; capture logs if it disconnects.
3. Next implement only DoH resolver discovery/validation with provenance and explicit user consent; do not introduce public proxy-node feeds or general-purpose tunnel protocols in this DNS-protection scope.


### 2026-12-03 — Build 84 failure analysis and CI correction
- Inspected GitHub Actions run 84 (`47100522407`) on commit `f8c498fd491b65850febca4cbacd24a11c84e7ef`.
- All 29 Python unit tests passed and `./gradlew --no-daemon clean testDebugUnitTest assembleDebug` completed with `BUILD SUCCESSFUL`; Kotlin compilation and Android unit-test task also completed.
- The APK verification step failed before artifact upload because the workflow still expected `versionCode='45'` while the v1.0.46 APK correctly reports `versionCode='46'`. The workflow had this stale check in both debug and signed-release verification.
- Corrected both workflow assertions to versionCode 46. No application source, UI, menus, navigation, or runtime behavior changed.
- CI correction commit: `fec12f08c76c981455dbdb174405f81f9eb7581e`.
- A fresh workflow run should verify APK package/version, zip alignment, signature and publish the debug artifact/release. Build 84 itself produced no downloadable artifact because the verification step failed.
- Device-level sustained-connectivity verification remains outstanding; this CI result does not establish that the previously reported disconnect is fixed.


### 2026-12-03 — Phase 2: selectable measured DoH resolver mode (v1.0.47)
- Added a selector in the existing DNS settings row for the existing default mode or measured DoH server mode; the choice is stored through the existing encrypted DataStore settings.
- Passed the selected mode through the VPN controller/service/adapter to the Python runtime and persisted it for Android sticky-service restoration.
- Added an allowlist of documented Cloudflare and Google DoH endpoints. In server mode, the Python runtime performs bounded HTTPS DNS queries, validates response media type and DNS transaction/question/rcode/answer before comparing measured latency, then selects the lowest-latency valid resolver. If all probes fail, it falls back to the existing RethinkDNS endpoint. Default mode retains existing resolver behavior.
- Added bootstrap IP entries for the allowlisted DoH hosts to avoid recursive hostname resolution through the selected resolver.
- Added pure unit tests for the allowlist and measured selector. No public proxy feed, VLESS/VMess engine, or general-purpose tunnel was added.
- Bumped app version to 1.0.47 / versionCode 47 and synchronized CI metadata checks and artifact names.
- The UI change is limited to the existing DNS settings control. DNS does not guarantee access to applications blocked at the network layer. Resolver performance and sustained connectivity still require physical-device testing.
- All changes are on `ci/android-apk-build-20261202`; `master` remains untouched. CI verification is pending.


### 2026-12-03 — Reported total connectivity failure: DNS-only TUN correction (v1.0.48)
- Rechecked the project handoff log first, then confirmed the working branch head was c4ae8ae53b1ffd8080e9d3b43a66b0c461def0bb, Build 104 was successful on that exact head, and the branch was 104 commits ahead / 0 behind master. Master was not modified.
- Root cause found in the prior architecture: the Android VPN interface had no route configured for the advertised DNS server and no code read DNS packets from the TUN file descriptor. The local HTTP proxy was also being configured as a system proxy, which does not make arbitrary applications route their traffic through it. This explains why the UI could report a ready local proxy while ordinary apps still had no usable DNS/network path.
- Replaced the misleading proxy-based VPN setup with a DNS-only TUN path:
  - The VPN builder now assigns a virtual DNS address (10.0.0.1) and routes only that /32 destination into the VPN. It does not install a default route and does not claim to tunnel all application traffic.
  - Added DnsPacketForwarder.kt to read IPv4 UDP DNS packets from the TUN descriptor, send the DNS wire query to the selected DoH resolver through the app's normal network (the app package is excluded from its own VPN), and write a correctly addressed/checksummed IPv4/UDP DNS response back to TUN.
  - Python runtime now exposes resolve_dns_wire, uses bounded HTTPS requests with trust_env=False, and validates DNS transaction ID, response flag, response code, and echoed question before returning a response.
  - Python readiness now means the DoH resolver selection has completed and the DNS resolver loop is active; it no longer means an unused local HTTP proxy listener is bound.
  - The service starts the TUN DNS forwarder before marking the connection ready, cleans it up with the VPN descriptor, and allows up to 20 seconds for resolver initialization (server-mode probes are bounded).
  - UI state now reads connection_requested as well as connection_ready, so resuming the activity during startup no longer makes the switch appear to turn off prematurely.
  - Stop commands now use startService rather than startForegroundService, avoiding a foreground-service startup deadline for a command whose only purpose is to stop the service.
- Added deterministic Python tests for raw DNS wire forwarding, response validation, resolver timeout bounds, and cleanup. Existing test coverage remains in place.
- Version bumped to 1.0.48 / versionCode 48; CI artifact/release names and metadata assertions synchronized.
- Changed files:
  - app/src/main/java/dev/mahdisml/webimmortalguards/net/DnsPacketForwarder.kt (new)
  - app/src/main/java/dev/mahdisml/webimmortalguards/net/VpnService.kt
  - app/src/main/java/dev/mahdisml/webimmortalguards/net/VpnAdapter.kt
  - app/src/main/java/dev/mahdisml/webimmortalguards/net/VpnController.kt
  - app/src/main/java/dev/mahdisml/webimmortalguards/ui/MainViewModel.kt
  - app/src/main/java/dev/mahdisml/webimmortalguards/Strings.kt
  - app/src/main/python/smlwb.py
  - app/src/test/python/test_smlwb.py
  - app/build.gradle
  - .github/workflows/android-apk-build.yml
- Verification: pending CI for this exact revision. Do not treat v1.0.48 as build-ready until Python tests, Kotlin/Gradle tests, APK metadata, alignment, signature and release asset checks pass.
- Scope/limitations: this implementation routes DNS only; it does not tunnel arbitrary application traffic or hide the device IP. The current packet forwarder handles IPv4 UDP DNS; IPv6 DNS and TCP DNS fallback still need explicit implementation and tests. DNS resolution cannot guarantee access to apps blocked at the network layer. Real-device tests are mandatory to verify DNS replies, app connectivity, startup, background persistence, and behavior after removing the app from Recents.
- Signing remains debug-only unless the workflow independently confirms persistent release signing secrets. No private signing credentials are requested or stored.
- All changes remain on ci/android-apk-build-20261202; do not merge to master without explicit approval.


### 2026-12-03 — SilanGuard launcher identity refresh (v1.0.49)
- Converted the approved SilanGuard shield-and-lock concept into a scalable Android adaptive launcher icon using a native VectorDrawable foreground and deep-navy background with cyan/green security accents.
- Updated both adaptive launcher variants to use the new foreground asset. The manifest already references these resources, so no manifest or navigation changes were needed.
- Kept the app's existing UI, menus, splash screen, and application ID unchanged.
- Bumped app version to 1.0.49 / versionCode 49 and synchronized CI APK/release naming and metadata checks to trigger a fresh APK build.
- Added app/src/main/res/drawable/ic_silangard_launcher_foreground.xml and updated the two mipmap-anydpi-v26 adaptive icon XML files plus values/ic_launcher_background.xml.
- Verification is pending the CI run for the final commit. The adaptive icon has not yet been confirmed on a physical Android launcher.
- All changes remain on ci/android-apk-build-20261202; master is unchanged.


### 2026-12-03 — UI refresh and Vazirmatn typography (v1.0.50)
- Rebuilt the greeting, home and settings screens with a consistent minimal dark-navy palette, cyan/green accents, rounded cards, clearer hierarchy, larger touch controls, Persian copy and RTL layout. Preserved existing navigation and the existing ViewModel callbacks for VPN start/stop, page navigation and persisted DNS mode selection.
- Reused the SilanGuard shield/lock vector as the brand mark in the welcome, home, settings and Android splash surfaces; the launcher adaptive icon already points to the same artwork.
- Replaced the old Ubuntu/Roboto typography mapping with Vazirmatn throughout Compose Material typography. Gradle downloads the pinned v33.003 regular TTF from the official project's jsDelivr distribution into generated Android resources before preBuild; the font license is included in app resources.
- Changed the settings mode selector to two explicit selectable cards while preserving the same persisted default/server values and toggle operation.
- Added explicit DNS-only scope messaging; no networking/service logic was intentionally modified.
- Bumped app version to 1.0.50 / versionCode 50 and synchronized CI artifact/release names and metadata checks.
- Build/test verification pending for the final commit. Physical-device visual and functional testing remains required.
- All changes remain on ci/android-apk-build-20261202; master is unchanged.

- Follow-up validation before CI: corrected Kotlin version-label interpolation so the displayed app version resolves dynamically; final source head is tracked separately from the earlier concurrent runs.
- Final implementation commits: MainActivity redesign `f8e1dab658221b44eb9490e102dc2bd32b956219`; Vazirmatn typography `6b8c57acb11c5b3805ea63772cbe2fd978e00f40`; palette `77b028d67700f6466ab2af804c39b0036c77ecc8`; theme `3323acb9c35e13b90b39a55a4733d883262c2db2`; pinned font Gradle task `9d1bff383b320a4c78e38bffd011b6c36d8476db`; CI/version metadata `335521f149e7f390d262b0cfd16f23a4ef6467e4` and `6238ac0ad4bd0a16b9780fbe42774e2a8c588198`; splash logo `ff8b3ab53e78152e56e4418f30b6dabe486c8451`; font license `1f4d25e2ae2606c7e6ef6fd09d00512d18811ec1`; version-label fix `f1fa5cf0389fb43a0b1adcda6c48a0e44ecfbc5b`.
- Build 126 (v1.0.49 launcher icon) completed successfully on its own earlier revision; it does not verify this UI/font update.
- The latest full UI/font revision still requires its own CI result. The app is not yet ready to distribute as v1.0.50 until Python tests, Gradle/Compose compilation, APK metadata, alignment, signature and release-asset checks pass.


### 2026-12-03 — Build 139 failure diagnosis and v1.0.51 compile correction
- Re-read this progress log and verified branch head before continuing. Build 139 on commit 4669069529e846479b6bb2e664df28379e12aef9 failed at Kotlin compilation; all 35 Python tests passed and the Vazirmatn download task succeeded.
- Compiler errors were localized to the Compose theme function-type declaration and the lifecycle observer call site in MainActivity. Corrected the function type to `content: @Composable () -> Unit` and made the lifecycle callback argument explicit.
- Bumped app version to 1.0.51 / versionCode 51 and synchronized Gradle, displayed version constants, and all CI artifact/release names and metadata assertions.
- Commits: Theme fix 8a97a894e5b3038b0f0aa62c3e5fc1f5874c749c; lifecycle call clarification 2e67f47a97dcdf6c16f640aac81f287fa127f6a0; Strings version 8583d6b12c9df47eae784aad1860a9078272467d; Gradle version 14cbd0a36228b1526e229703becd9234bc8e7b78; CI version synchronization 66f0ed1198b445fa9224574a8145dfc2297554d3.
- A fresh CI run is required for the exact final head. No APK is considered ready until Kotlin compilation, Android tests, APK metadata, zip alignment, signature and release asset checks pass.
- No physical Android device is available for lifecycle/network testing in this workflow.
- All changes remain on ci/android-apk-build-20261202; master is unchanged.

### 2026-12-03 — Reference-project review: Intra and Hiddify
- Reviewed the official Jigsaw-Code/Intra DoH resolver and tunnel integration source, including response telemetry, explicit DoH status reporting, validated probe replies, bounded TCP/TLS behavior, confirmed-IP fallback and session lifecycle patterns.
- Reviewed hiddify/hiddify-app README and project scope. Its automatic latency-based endpoint choice and explicit connection-state presentation are useful product patterns, but its sing-box/Xray multi-protocol proxy engine is outside SilanGuard's DNS-only scope and is not being integrated.
- Direct code reuse from Hiddify is not approved pending a clear applicable license review; prefer independent implementation of compatible DNS-only reliability patterns.
- Proposed safe adoption: per-query DoH result telemetry, health state with last-success/last-error, bounded retry/fallback between the documented DoH allowlist, network-change re-probing, and DNS response validation for both A and AAAA. These require tests and must not imply general traffic tunneling or bypass guarantees.


### 2026-12-03 — DoH session reuse, health telemetry and bounded fallback (v1.0.52)
- Revalidated the branch head before editing: `cd5d04467e2d10401f77e1f3547e73583ce407ea`; latest CI Build 145 passed on that exact head. Working branch remains `ci/android-apk-build-20261202`; master remains untouched.
- Added a process-wide reusable HTTPS session for DoH with environment proxy inheritance disabled, so repeated DNS requests can reuse TLS connections.
- Added in-memory per-resolver health telemetry (success/failure totals, last successful latency, last error, and last-check monotonic time) without logging DNS payloads or user query names.
- Server mode now tries the measured/selected allowlisted resolver first, then the other documented resolver, and finally the existing default resolver; each request has bounded connect/read timeouts and strict DNS transaction/question/response validation. Default mode continues to use only the default resolver.
- Added deterministic tests for session reuse, telemetry, bounded fallback and rejection of mismatched responses.
- Bumped app version to 1.0.52 / versionCode 52 and synchronized Gradle, displayed version constants, and CI APK metadata/release names.
- No public proxy subscriptions, proxy tunnel engine, anti-filter fragmentation behavior, or general traffic tunneling were added. DNS-only routing scope and existing UI/navigation remain unchanged.
- Verification is pending the CI run for the final branch head. Real-device DNS and sustained-connectivity testing remains required; no physical-device success is claimed.
- All changes remain on `ci/android-apk-build-20261202`; do not merge to master without explicit approval.

- Follow-up hardening: updated legacy DoH wire tests to assert that the shared session remains open across queries, and explicitly closes the shared session when the engine stops. Also records invalid HTTP/content-type resolver probe results in health telemetry. Commits: tests `e044cb980d45b65210da5aee6fdf711ace10e9e6`; session cleanup/telemetry `db0dae17dab8cb2edea10352c19943d8e61e1253`.
