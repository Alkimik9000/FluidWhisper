# Building FluidVoice on macOS

This fork builds the native macOS app from `Fluid.xcodeproj` (Swift 5.9+, macOS 15+).

## Prerequisites

- macOS 15 (Sequoia) or newer
- Xcode 16+ with command line tools (`xcode-select --install`)
- Network access for Swift Package resolution (Hummingbird, FluidAudio, transcribe-cpp-swift, DynamicNotchKit, AppUpdater, PromiseKit, zeppelin-embed)
- ~10 GB free disk for DerivedData and package caches

## Quick build (unsigned)

```bash
cd ~/FluidVoice
./macos/build_macos.sh
```

The script wraps the repo's own `build.sh unsigned` profile, which calls:

```bash
xcodebuild -project Fluid.xcodeproj -scheme Fluid -configuration Debug \
  -derivedDataPath ./DerivedData \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO
```

## Output

- App bundle: `DerivedData/Build/Products/Debug/FluidVoice Debug.app`

## First launch on a fresh machine

Unsigned bundles are blocked by Gatekeeper:

```bash
xattr -dr com.apple.quarantine "DerivedData/Build/Products/Debug/FluidVoice Debug.app"
open "DerivedData/Build/Products/Debug/FluidVoice Debug.app"
```

Then grant, in System Settings -> Privacy & Security:

- Microphone
- Accessibility (required for global hotkey and auto-paste)
- Input Monitoring (required to observe the dictation hotkey)

Permissions in an unsigned build must be re-granted after every rebuild.

## Signed build

`./build.sh` (default `public` profile) signs with the first available
`Apple Development` identity and uses its team ID. If no identity is present it
falls back to the unsigned path. Override with `FLUIDVOICE_DEVELOPMENT_TEAM`.

## Architecture note

`swift build` alone produces a bare executable, not an app bundle — the bundle
(Frameworks, Helpers, Info.plist, entitlements) comes from the Xcode project, so
`xcodebuild` is the supported path. On Apple Silicon pass
`ARCHS=arm64`, on Intel `ARCHS=x86_64` (Xcode picks the host arch by default).

## Verification checklist

1. `open` the app and confirm the menu bar icon appears.
2. Set a hotkey, dictate, confirm text lands in the focused field.
3. Confirm transcription runs locally (FluidAudio/Whisper) with no network if
   cloud providers are disabled.
