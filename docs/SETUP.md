[PrismRush](../README.md) / Installation

# Set up PrismRush on Windows x64

The extension provides the editor. Its companion program downloads and encodes video. Both are in the [Windows ZIP](https://github.com/achivednothing/PrismRush/releases/download/v0.3.2/PrismRush-v0.3.2-Windows-x64.zip). GitHub’s automatic **Source code** archives do not include the compiled programs.

## 1. Prepare Windows

Use a current [Brave desktop browser](https://brave.com/download/) and [.NET Framework 4.8](https://dotnet.microsoft.com/en-us/download/dotnet-framework/net48) or a newer 4.x runtime. The release was tested on Windows 11 x64. You need all three executables below for setup.

| Tool | Where to get it | What to look for |
| :-- | :-- | :-- |
| `ffmpeg.exe` and `ffprobe.exe` | [Windows builds linked by FFmpeg](https://ffmpeg.org/download.html#build-windows) | Extract a full Windows build with `zscale`, `hue`, 10-bit `libx265` and AAC. Keep the `bin` folder intact. |
| `yt-dlp.exe` | [Official yt-dlp releases](https://github.com/yt-dlp/yt-dlp/releases/latest) | Download the Windows x64 standalone executable named `yt-dlp.exe`. Keep it in a permanent folder. |

**Add folders to your user Path.** Search Start for **Edit environment variables for your account**. Under **User variables**, edit `Path`. Use **New** for each folder containing the tools, not for individual `.exe` files. Choose folders only you or your administrator can modify. Confirm the dialogs and open a **new** PowerShell window.

```powershell
where.exe ffmpeg.exe
where.exe ffprobe.exe
where.exe yt-dlp.exe
ffmpeg -hide_banner -filters | Select-String 'zscale|hue '
ffmpeg -hide_banner -h encoder=libx265 | Select-String 'yuv420p10le'
ffmpeg -hide_banner -encoders | Select-String ' aac '
yt-dlp --ignore-config --no-plugin-dirs --version
```

If a tool is missing, fix its path first. If several copies appear, check which one setup selects. Setup checks that files exist, not whether they are trustworthy or support every codec.

## 2. Verify and extract

The packaged Windows programs are **unsigned**. Compare the ZIP's SHA-256 with [SHA256SUMS.txt](https://github.com/achivednothing/PrismRush/releases/download/v0.3.2/SHA256SUMS.txt) before opening it. From PowerShell in your download folder:

```powershell
Get-FileHash .\PrismRush-v0.3.2-Windows-x64.zip -Algorithm SHA256
```

A matching hash checks file integrity, not publisher identity. If the hash differs or you don't trust the build, stop. The [source build guide](BUILD.md) is an alternative.

Use **Extract All**. Move the extracted folder to a permanent, writable location under your account **before** running setup. It should look like this:

```text
PrismRush-v0.3.2-Windows-x64/
  Setup.cmd
  START-HERE.txt
  extension/   manifest.json, editor, worker, icons
  native/      Setup.exe, PrismRush.exe
```

## 3. Connect Brave

1. Double-click `Setup.cmd`. Choose **I** to see the detected executables and output path. Confirm with **Y** only if you recognize the paths. **C** checks without installing. Do not run as administrator.
2. In Brave, open `brave://extensions`. Enable **Developer mode**, click **Load unpacked** and select the `extension` folder containing `manifest.json`.
3. Check that the ID is `memknhdihefpeohojahjhgdiamjfeedb`. Pin PrismRush in the Extensions menu. Click the camera to open the editor.
4. [Download the SDR example](https://github.com/achivednothing/PrismRush/releases/download/v0.3.2/Afterglow-SDR.mp4). Drag it into the viewer and choose **Export HDR10**. Look for a 1080 × 1920 file in your Windows **Videos** folder under **PrismRush**. The sample is silent.

For a terminal-only check from the extracted folder, run `.\Setup.cmd --check`. After installation, `registered` should be `true` and `conflict` should be `false`. The check prints local paths. Don't post them publicly.

## Troubleshooting

| Symptom | Next step |
| :-- | :-- |
| The helper isn't connected | Use **C** in setup. Confirm the extension ID and that you registered this folder under the same Windows account. Close and reopen Brave after changes. |
| Setup reports another copy | Remove the registration with **R** from the original folder first. Don't overwrite a different registration. |
| The link is refused | Copy the full `https://www.tiktok.com/@…/video/…` address. Check the creator allows saving and that the post is public. Private videos, photo posts and missing permissions are not supported. |
| No supported playback format | Update yt-dlp from its official release page. If the post still lacks a supported playback MP4 with audio, use a local file you’re allowed to edit. |
| Colors look flat or too bright | Check HDR is enabled on the display and that your player handles HEVC Main 10 and PQ. Reduce brightness or saturation for a gentler grade. |
| Export stops | Check available space and the FFmpeg capabilities above. Try 1× on a short SDR clip. Outputs over 4 GiB are rejected. Keep the editor tab open during encoding. |

## Update or uninstall

Finish any downloads or exports and close all PrismRush editor tabs first.

**In-place update from 0.3.1 to 0.3.2:**

1. [Verify and extract](#2-verify-and-extract) the 0.3.2 ZIP into a separate folder.
2. Copy only `native/PrismRush.exe` and `extension/manifest.json` from that folder over the matching files in your existing installation. Keep the installation path, `native/host.json` and `native/tools.json` unchanged.
3. Open `brave://extensions` and click **Reload** on PrismRush. You don't need to rerun setup.

**Full update or uninstall:** In the **old** folder, run `Setup.cmd` and choose **R**. Remove the extension in `brave://extensions`. Saved video files stay in place. You can now delete the old app folder. To update, install the new release from its own permanent folder. If you only moved a dependency, remove and register the same helper again to refresh the recorded paths.

[Back to the editor guide](../README.md) · [What setup changes](PRIVACY.md)
