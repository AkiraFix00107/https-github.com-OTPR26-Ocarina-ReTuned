# Android startup diagnostics

## Custom graphics drivers

Settings → Graphics → Choose custom driver imports a compatible ARM64 Android
driver ZIP. Adreno drivers do not work on Mali. Experimental Mali support accepts
Android-compatible PanVK packages for the device's GPU and kernel; ordinary Linux
Mesa drivers are not suitable. We have not tested this feature on Mali hardware.

The app copies the driver into private storage and tests it in a separate process
before changing the selection. Failed checks leave the previous selection intact.
A successful startup check does not guarantee correct rendering or performance.
Restart to apply a selection, or choose Use system driver to revert. The existing
startup-recovery screen also offers system-driver recovery after a crash.

The system Vulkan driver is selected by default; importing a custom driver is
optional. Vulkan 1.1 is the renderer's baseline. Synchronization2 and dynamic
rendering are used only when available; NRI falls back to legacy queue submission,
barriers, and render passes. Mali support remains experimental and has not been
tested on hardware.

Prepared installations, their launch profile, settings, caches, and saves live
under the first directory returned by `getExternalMediaDirs()`
(`Android/media/<package>`). On an app update, legacy internal prepared data is
copied and verified before the old copy is removed. Back up this folder before
uninstalling; restoring it after reinstall lets the app find the existing
`native-launch.json` and compiled game module. Android loads executable modules
from the app-private `native-runtime` cache; that copy is recreated from the
verified media-folder module when needed, while the launch profile and game data
remain in `Android/media`.

The Android workflow uses one persistent signing identity. Configure the GitHub
Actions secrets `ANDROID_RELEASE_DEBUG_KEYSTORE_BASE64`,
`ANDROID_RELEASE_DEBUG_KEYSTORE_PASSWORD`, and
`ANDROID_RELEASE_DEBUG_KEY_PASSWORD` with a JKS containing the
`android-release-debug` alias. Generate and retain that keystore outside the
repository; do not commit the JKS or passwords. The workflow fails rather than
silently generating a different signing key when the secrets are missing. An APK
already installed with an earlier, randomly generated key cannot be updated with
the new identity; preserve its game data before replacing that APK.

## Reporting startup failures

If Ocarina ReTuned closes unexpectedly, open it again. On supported Android versions, a recovery screen offers **Copy report** and **Continue to app**.

You can also open **Startup diagnostics** from first-time setup or the save-file manager. Paste the copied report into your GitHub issue, along with whether the ROM chooser appeared and what you last saw.

The report includes the app version, device model, Android version, memory availability, advertised Vulkan capabilities, last recorded startup stage, and any captured failure. Native exception text is included up to 2,048 characters, with control characters replaced; review it for paths or other private details before sharing. Java stack reports and native tombstones remain structurally filtered. Nothing is uploaded automatically.

Native startup checkpoints cover module loading,
fonts, guest memory, Vulkan, shader preparation, and guest execution. Each records
system memory availability, process PSS, and native heap usage. Android's exit PSS
and RSS are included when available; these are sampled values, not peak usage.
Available memory shown after reopening is not the memory available at the crash.
The renderer also records its queried Vulkan API, vendor ID, and driver version,
separately from Android's advertised feature values.

The next diagnostics update distinguishes instance creation, surface creation,
physical-device selection, logical-device creation, pipeline-cache creation, and
command-resource creation. Candidate Vulkan versions are recorded before adapter
selection, including when the renderer rejects a candidate. The renderer requires
Vulkan 1.1; Android's advertised feature version alone does not establish the
driver's runtime version.

Caught native exceptions mark recovery as pending and retain their bounded `what()`
text so otherwise-unclassified Vulkan failures can be diagnosed. Java linker errors
can retain a missing symbol or a known library name.

On Android 12 and later, an available native tombstone is reduced to the signal,
up to 12 frames from the crashing thread, module-relative program counters, known
library names, and build IDs. Raw tombstones, absolute addresses, paths, function
names, command lines, messages, and memory contents are not exported. Unknown
libraries are reported as `other native library`. Missing, oversized, or malformed
traces produce a short unavailable message. These diagnostics do not install or
select replacement Vulkan drivers.

Android 11 and later can report previous native crashes, initialization failures, low-memory exits, and apps that stopped responding. Android 10 can retain Java failures and startup checkpoints, but cannot retrieve previous native exit reasons. An advertised Vulkan version does not establish that the renderer works correctly on that driver.
