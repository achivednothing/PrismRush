# Changelog

## [0.3.2](https://github.com/achivednothing/PrismRush/releases/tag/v0.3.2) · TikTok playback formats

- PrismRush now selects the highest-resolution playback MP4 with audio from `play`, `h264_*` and `bytevc1_*`. If none qualify, it stops rather than falling back to the watermarked download.
- [Upgrading from 0.3.1](docs/SETUP.md#update-or-uninstall) only requires replacing two files in place and reloading the extension.

## [0.3.1](https://github.com/achivednothing/PrismRush/releases/tag/v0.3.1) · First public release

### Import

- Paste a full TikTok video URL, a short link or share text containing one link. Check download eligibility before requesting playback media with yt-dlp.
- Load a clip from the current TikTok post with the Brave toolbar, or open a local SDR MP4 by file picker or drag and drop.

### Edit and export

- Compare the original with a boosted SDR preview in a charcoal editor with orange camera and iris artwork.
- Choose 1×, 2× or 4× Lanczos scaling within the 4K limit. Default grade: 350% brightness and 210% saturation.
- Write a separate 10-bit HEVC HDR10 file with BT.2020/PQ signaling. Retain the first audio track as AAC when present.

### Distribution

- Windows x64 ZIP with a per-user setup menu, read-only preflight and uninstall option.
- Matching SDR and HDR10 examples, SHA-256 checksums, source build instructions and isolated browser tests.

[Installation and limitations](docs/SETUP.md) · [Data handling](docs/PRIVACY.md)
