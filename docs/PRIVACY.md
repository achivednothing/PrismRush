[PrismRush](../README.md) / Privacy

# What leaves your PC?

**A local MP4 stays on your computer.** The editor opens a browser object URL. For export, it sends the clip in chunks to the local Windows helper, which runs FFprobe and FFmpeg. PrismRush has no account system, telemetry endpoint or cloud renderer.

**A TikTok download needs the network.** When you submit a link, the extension asks Brave for the relevant site permission. It strips query parameters from supported links, fetches the public page without browser credentials and checks the post ID, author, visibility, download settings and available download address. Short links may redirect to the full post. A toolbar import instead reads metadata from the tab you selected, which can reflect your signed-in state.

The extension sends the post ID and handle to the helper, not your cookies, a command line or a signed CDN link. The helper builds the TikTok URL and invokes yt-dlp without importing your browser profile. TikTok and its media providers can see the requests, including your IP address. FFmpeg repackages the selected video and audio without re-encoding them. The file can differ from the remote container even though these streams are copied.

## Brave permissions

| Permission | Purpose |
| :-- | :-- |
| `activeTab` and `scripting` | Inspect an eligible video page you selected with the toolbar button. There is no always-on content script. |
| `nativeMessaging` | Talk to `local.prismrush.encoder` on your computer. |
| Optional HTTPS access to `www.tiktok.com`, `vm.tiktok.com`, `vt.tiktok.com` | Resolve full or short links you submit. Revoke site access from the extension details in Brave. |

## Files and settings

- **Setup** writes `native/host.json` and `native/tools.json` beside the helper. They contain absolute paths. It registers `HKCU\Software\Chromium\NativeMessagingHosts\local.prismrush.encoder` for your Windows account. The host manifest allows the PrismRush extension ID only. Only install a copy you trust.
- **Originals** use Brave's normal download behavior. Your browser may record downloads and editor tabs, including the numeric post ID for a toolbar import. The extension doesn't keep a separate library or link history.
- **HDR exports** go to your Windows Videos folder under `PrismRush`. Jobs use temporary `.prism-…` directories there. A crash or forced termination can leave files behind. Check that no job is running before cleaning up leftovers. Cloud sync of your own folders is outside the extension's control.
- **Removal** unregisters the helper from its installation folder and removes the two JSON files. Remove PrismRush from Brave separately. Neither step deletes your saved videos.

If you report a problem, remove user paths, post IDs, signed URLs and account information. Do not attach configuration files, private clips or cookies.
