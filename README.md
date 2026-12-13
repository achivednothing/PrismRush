<p align="center">
  <img src="docs/images/prismrush.png" width="100%" alt="PrismRush · HDR Studio for Brave on Windows">
</p>

<p align="center"><strong>Save an eligible TikTok clip or open an MP4. Keep the original and export a brighter HDR10 copy on your PC.</strong></p>

<p align="center">
  <a href="https://github.com/achivednothing/PrismRush/releases/download/v0.3.2/PrismRush-v0.3.2-Windows-x64.zip"><img src="docs/images/download.png" width="266" alt="Download PrismRush v0.3.2 for Windows x64"></a>
</p>

<p align="center">
  <a href="docs/SETUP.md">Installation</a> &nbsp; · &nbsp;
  <a href="https://github.com/achivednothing/PrismRush/releases/tag/v0.3.2">Release notes</a> &nbsp; · &nbsp;
  <a href="https://github.com/achivednothing/PrismRush/releases/download/v0.3.2/SHA256SUMS.txt">Checksums</a> &nbsp; · &nbsp;
  <a href="docs/PRIVACY.md">Privacy</a> &nbsp; · &nbsp;
  <a href="docs/BUILD.md">Build from source</a>
</p>

![PrismRush running in Brave with Afterglow loaded, a portrait preview on the left and scale, brightness, saturation and export controls on the right](docs/images/editor.png)

### Try the shot above

**Afterglow** is a three-second, silent animation made for this release. Open the [SDR source · 540 × 960](https://github.com/achivednothing/PrismRush/releases/download/v0.3.2/Afterglow-SDR.mp4) in PrismRush and press **Export HDR10**. Or download the [finished HDR10 clip · 1080 × 1920](https://github.com/achivednothing/PrismRush/releases/download/v0.3.2/Afterglow-HDR10.mp4) to check playback before installing anything.

## Install on Windows

The ZIP includes the unpacked Brave extension, a Windows helper and setup. **FFmpeg, FFprobe and yt-dlp are separate downloads.** You don't need Python or Node.js to use the release.

1. [Set up the three tools](docs/SETUP.md#1-prepare-windows) and make sure they are on your user `Path`.
2. Extract the **Windows x64 ZIP** into a folder you plan to keep. Run `Setup.cmd`, choose **I**, review the paths and confirm with **Y**.
3. Go to `brave://extensions`, enable **Developer mode**, click **Load unpacked** and select the `extension` subfolder. Pin the orange camera to the toolbar.

[Step-by-step setup, updates and troubleshooting →](docs/SETUP.md)

## Work with a clip

| Start from | What to do | Where the result goes |
| :-- | :-- | :-- |
| TikTok link | Paste a single public video link and press **Enter** or **Download MP4**. Allow the requested site access. | Brave downloads the MP4 and the editor opens it for preview. |
| Open TikTok post | Click the camera, then **Load TikTok clip**. Choose **Save original MP4** if you want a copy. | Preview first. Brave handles the optional save. |
| Local video | Drag an SDR MP4 into the viewer or click **Open MP4**. | The source stays in place. No upload. |

Use **Original** and **Boosted** to compare the preview. The switch affects the viewer only. **Export HDR10** uses your slider settings and writes a new MP4 to `Videos\PrismRush`. Keep the tab open until you see the saved path.

## Set the look

| Control | Default | Range |
| :-- | --: | :-- |
| Upscale | **2×** | 1×, 2× or 4×, capped at 3840 × 2160 or the portrait equivalent |
| Brightness | **350%** | 100–500%, mapping SDR white to 200–1,000 nits |
| Saturation | **210%** | 50–300% |

The default grade maps white to **700 nits**. For a softer first pass, set brightness and saturation to 100%, then raise each separately. **Reset** brings back the boosted grade.

The browser shows an approximate SDR preview. The Windows helper resamples with Lanczos, converts the color signal to BT.2020/PQ and encodes 10-bit HEVC. It keeps the first audio track as AAC when present. This is a creative SDR-to-HDR conversion: it can't recover clipped highlights or detail missing from the source. Judge the exported file on an HDR display with HEVC Main 10 playback.

## What works

- **Input:** a standard square-pixel SDR MP4, up to 200 MiB, 10 minutes and 4K. The encoder rejects already-HDR and unsupported wide-gamut inputs.
- **TikTok:** only save clips you own or have permission to use. PrismRush checks for a public video with downloads enabled. It uses local yt-dlp to select the highest-resolution playback MP4 with audio from `play`, `h264_*` and `bytevc1_*`. If none qualify, PrismRush stops instead of using the watermarked download. It doesn't remove marks embedded in the video.
- **Local processing:** the helper runs for the job. No PrismRush account, cloud encoder or analytics. TikTok downloads still contact TikTok and its media servers. [See the data flow and permissions.](docs/PRIVACY.md)

[Report an issue](https://github.com/achivednothing/PrismRush/issues/new/choose) · [Test the encoder](docs/BUILD.md#run-the-checks) · [Changelog](CHANGELOG.md)

Independent project. Not affiliated with Brave, TikTok, FFmpeg or yt-dlp.
