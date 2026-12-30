# LiveChat XR

![LiveChat XR](assets/brand/svg/livechat-xr-lockup-dark-background.svg)

The approved Visor App Tile assets and their source/licence are in [assets/brand](assets/brand); see the [brand guide](docs/brand.md).

**Catch chat between shots.** If the game runs on your PC, LiveChat XR puts a few lines of stream chat in a small Windows PCVR banner. If the game runs on your Quest, use the separate hosted relay to send chat to Discord. Both routes support TikTok LIVE, Twitch and YouTube.

**The Windows app and hosted relay are free to use.** No checkout is required to connect your channels. Hosted one-time and monthly contributions are optional and do not unlock features.

| Path | How it works | Start here |
|---|---|---|
| **Windows PCVR overlay** | A tray app reads chat; an OpenXR layer draws short, head-locked banners in selected D3D11 games | [Install and first run](docs/user-guide.md#pc-first-run) · [Download installer](https://livechat.deliciouswines.org/download) |
| **Quest standalone via Discord** | The hosted relay posts chat to your Discord channel, with display handled by Discord on Quest; no LiveChat XR PC app | [Quest setup and notification test](docs/user-guide.md#quest-first-run) · [Connect relay](https://livechat.deliciouswines.org/) |

**Check compatibility first:** PC requires Windows 10/11 x64, an OpenXR/Direct3D 11 game and administrator rights to install. D3D12 and Vulkan are unsupported. The repo previously recorded the Meta PC version of Population: ONE on Quest 3 via Virtual Desktop as tested; other combinations need testing. Standalone in-game Discord pop-ups and timed five-minute setup remain unverified in newcomer QA. Follow the guide's test checkpoint before relying on chat during a stream.

The PC banner batches comments (seven seconds and three selected lines by default), prioritizes gifts/support in gold, summarizes overflow and skips your own normal comments. It is not a full chat-history viewer. The PC app can optionally also post to Discord; leave that field empty if your hosted relay already feeds the same channel.

Discord delivery is separate from the banner: every queued chat message is sent in arrival order, in posts of at most five lines and 2000 characters. The sender limits attempts to 25 per minute and retries Discord rate limits. Only unsent backlog older than 60 seconds is collapsed into `+N earlier messages`; your relay account shows cumulative delivered, queued and collapsed counts. The queue is in memory, so stopping/restarting the relay discards pending delivery.

## First steps

- **PC:** download `LiveChatXR-Setup-<version>.exe` from release **Assets**, run it, enter your TikTok handle, Twitch channel and/or YouTube handle in Settings, save, start the chosen game and **Send test banner**. YouTube chat is read from your channel's public live page (Super Chats and memberships show in gold); no API key or login is needed, and your own messages are skipped. The installer is unsigned, so Windows SmartScreen may warn; verify it first with `gh attestation verify LiveChatXR-Setup-<version>.exe -R DeliciousHouse/livechat-xr` ([release verification](docs/deployment.md#verify-a-release-download)). Restart the game after placement/game-list changes.
- **Standalone:** install Discord from Meta Horizon Store, sign in, enter your channel at the hosted relay and press **Log in or sign up with Discord**, then **Send test message** on your private manage page. Verify the actual Discord channel first, then notifications outside and inside the game. No unofficial APK is required.
- **Hosted pricing:** With donation mode enabled (`DONATE_URL` set), every streamer and every saved channel runs free. The relay asks for optional [donations](https://buy.stripe.com/8x200kaXv3rQ5XmcV90x203); no donation is needed to activate channels. Self-hosted servers without donation mode retain priced plans. The open-source PC app has no subscription gate. [Billing and cancellation](docs/user-guide.md#pricing-and-billing) · [Privacy](https://livechat.deliciouswines.org/privacy).
- **Relay account:** your private manage page shows channel status and lets you edit settings or replace a deleted Discord webhook without losing your plan. Lost the link? **Already set up? Log in** signs you in with Discord and opens it. **Something's wrong** saves a diagnostic without credentials or chat. [Account help](docs/user-guide.md#how-to-correct-a-stream-name).

## Turn TikTok LIVE viewers into followers (PC app)

While you stream on TikTok, the PC app can put a short follow ask on your banner: when a viewer who doesn't follow
you yet sends their **second** chat message, the next banner adds `» follow for the next sword-only run`. Each viewer
gets it at most once per stream, and at most one ask shows every 90 seconds across all viewers (a viewer who was
skipped by that limit gets it on their next message). Known followers are never asked; when TikTok doesn't say whether
someone follows, they are asked. Change the text in **Settings → TikTok follow ask**, or clear it to turn asks off.
Twitch chat never gets the ask (anonymous Twitch chat doesn't carry follow status), and the hosted relay never sends it.

Each TikTok LIVE connection also appends one summary line to `sessions.jsonl` in the data folder (next to `app.log`):

```json
{"start": "2026-10-09T20:00:05+00:00", "end": "2026-10-09T21:12:40+00:00", "channel": "@you", "peak_viewers": 14, "new_follows": 3, "asks_shown": 5}
```

`new_follows` counts distinct viewers whose follow TikTok reported during that connection; `peak_viewers` is the highest
live viewer count TikTok sent (`null` if none arrived). If the connection drops and reconnects mid-stream, that is a
new line. This works even with the ask turned off. Details: [reference](docs/reference.md#pc-settings).

## Documentation

Private Pop1 discovery foundation is opt-in server configuration, not a public launch. It adds
Twitch/YouTube collectors and signed Discord interactions alongside (not instead of) hosted chat.
The configured private test guild has signed listing/proof commands; the web listing checklist is
disabled outside the isolated test harness. Missing discovery configuration leaves chat running unchanged. The source implementation replaces a
cached list only after Discord confirms that message is missing, during the normal update window;
failed creation attempts wait at least five minutes before another attempt. This recovery has offline
fixture coverage, not live Discord/device acceptance. See the
[runtime contract and runnable coverage ledger](docs/network-foundation.md) for scope and rollback.
The [incident, sanitized backup/restore and retention contract](docs/network-operations.md)
documents the implemented core; host installation and public activation remain separate.
The [private web and policy evidence ledger](docs/network-web.md) covers separate Discord identity,
manage-page consent/removal, admin totals, privacy/terms and labelled private demo captures—not a live launch.

| Document | Use it for |
|---|---|
| [User guide and FAQ](docs/user-guide.md) | Illustrated first runs, webhook setup, name correction, billing, cancellation and troubleshooting |
| [Reference](docs/reference.md) | Settings/defaults, files, commands, environment variables and HTTP interface |
| [Architecture](docs/architecture.md) | How the PC layer/app and hosted relay share chat, plus limits and trade-offs |
| [Development](docs/development.md) | Local environment, tests, empty local relay and verification evidence |
| [Operations](docs/operations.md) | Dora service map, admin/backup diagnosis and canonical release/deploy runbook ownership |
| [Cache inspection](docs/inspection.md) | Source-bound sanitized read-only inspector; not live collection or activation |
| [Roadmap](docs/ROADMAP.md) | Product decisions, phases, gates and backlog |
| [Contributing](CONTRIBUTING.md) | Scoped changes, draft PRs, tests and safe reports |

## Safety and support

Experimental standalone audio only: [Quest background-audio probe runbook](probe/quest-audio/quest-audio-probe-runbook.md).
This debug APK loops numbered speech; it is not chat TTS. Physical Quest / Population: ONE
coexistence is still unverified; APK delivery does not pass the background-audio feasibility gate.

The PC layer runs inside the game process. Only enable it where third-party OpenXR overlays are allowed; anti-cheat compatibility is not guaranteed. Uninstall removes its machine-wide registration. `LIVECHATXR_DISABLE=1` in the game's environment is the layer kill switch.

Viewer text is posted to Discord with mentions disabled and link previews suppressed, and one chat message is always one banner line.

Webhook URLs, private manage links, keys, config files and backups can grant access or contain private data. Do not post them in support issues. **Stop and delete does not cancel paid billing**; use the Stripe billing portal separately. See [troubleshooting](docs/user-guide.md#troubleshooting) or [report a problem](https://github.com/DeliciousHouse/livechat-xr/issues) with sanitized steps and your platform/version.

For isolated relay simulation and visible Windows Settings without touching the installed profile,
see [QA fixtures](docs/qa-fixtures.md). CI also uploads `LiveChatXR-Portable` for alternate-data testing
without running an installer.

## License

MIT for LiveChat XR's code. Bundled components keep their own licenses; see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md). Not affiliated with TikTok, Twitch, Meta or the Khronos Group.