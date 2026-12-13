[PrismRush](../README.md) / Engineering

# Build and verify

Build in a **fresh checkout**, separate from the folder registered with Brave. The build refuses to replace a configured helper. The extension is plain HTML, CSS and JavaScript modules. There is no npm install, bundler or remote runtime code.

## Package the Windows release

Use Windows x64, Python 3.11 or later and the .NET Framework 4.x x64 C# compiler at `%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe`. From PowerShell:

```powershell
git clone --branch v0.3.1 https://github.com/achivednothing/PrismRush.git
cd PrismRush
python tools/build.py
```

This compiles `native/Setup.cs` and `native/PrismRush.cs` with `System.Web.Extensions.dll`. The package contains only the runtime allowlist, two compiled programs, a setup menu and a text guide. The version comes from `extension/manifest.json`. Look in `dist` for the ZIP and its checksum. Rebuilds can have different hashes because the compiler and ZIP format include build-specific data. Release checksums apply to the published files only.

## Run the checks

Use the [runtime tools](SETUP.md#1-prepare-windows), a full FFmpeg build with `libx264` and `lavfi` for the generated test clip, Node.js 22+ and a recent Brave desktop build supporting `Extensions.triggerAction` in its debugging protocol. The browser test looks under `%ProgramFiles%` unless `BRAVE_EXE` points to a different Brave executable.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install 'Pillow>=12.1' 'websockets>=15' 'psutil>=6'
.\.venv\Scripts\python.exe tools/check.py
python tests/source_tree.py
```

`tools/check.py` rebuilds the package and creates a two-second, 24 fps SDR test chart with audio in `review/` if it isn't there. It uses disposable directories under `.test-temp/` or `PRISMRUSH_TEST_TMP`. The source-tree check examines the Git index, so it requires a clone rather than an extracted ZIP.

| Layer | What the tests check |
| :-- | :-- |
| Extension | Link parsing, permission scope, public-post checks, MP4 box validation, transfer ordering and cancellation |
| Windows helper | Message framing, invalid requests, size and track limits, audio timing, rotation, signal tags and shutdown |
| Signal | Decode neutral and colored patches. Compare linear luminance and a channel-based saturation measure at 100% and the default boosted grade. |
| Brave | Toolbar and link flows with controlled responses, imported MP4, preview, permission denial, keyboard interaction, layout and error states |
| Package | Exact ZIP contents, setup preflight, hash and file paths from an extracted copy |

The browser suite uses disposable profiles, fixture posts and a test transport for native messaging. The export relay runs the actual compiled host. This tests the UI and encoder without altering registration or relying on a live TikTok response. It does not test a real permission dialog or guarantee that a given live post is downloadable. Use the [manual first export](SETUP.md#3-connect-brave) to confirm your installed setup.

## Inspect the result

```powershell
ffprobe -v error -show_entries stream=codec_name,width,height,pix_fmt,color_space,color_transfer,color_primaries -of compact review/Boosted-HDR10.mp4
```

The generated chart should export at 540 × 960 as HEVC `yuv420p10le`, matrix `bt2020nc`, transfer `smpte2084`, primaries `bt2020`, with AAC audio. The tests verify signal values in addition to container labels. Display brightness depends on your player, tone mapping and panel.

## Source map

- [`extension/worker.mjs`](../extension/worker.mjs) opens the editor. [`link.mjs`](../extension/link.mjs) and [`source.mjs`](../extension/source.mjs) validate links, post metadata and MP4 structure.
- [`extension/bridge.mjs`](../extension/bridge.mjs) exchanges acknowledged 192 KiB chunks with the helper.
- [`native/PrismRush.cs`](../native/PrismRush.cs) validates requests, calls the pinned media tools and checks output before moving it into place.
- [`native/Setup.cs`](../native/Setup.cs) handles the per-user registration. [`tools/build.py`](../tools/build.py) defines the distribution allowlist.
