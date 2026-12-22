# Maintaining DUMB Star

This guide is for whoever works on DUMB Star next, which may be future you
or an AI assistant. It covers how the pieces fit, why they were built this
way, what is still untested, and how to make common changes.

For what DUMB Star is and how to install it, see the
[README](../../.github/README.md).

**Contents**

1. [Status](#1-status)
2. [Accounts, repositories and secrets](#2-accounts-repositories-and-secrets)
3. [How upstream Pi-Star OS works](#3-how-upstream-pi-star-os-works)
4. [What DUMB Star changes](#4-what-dumb-star-changes)
5. [Why it is built this way](#5-why-it-is-built-this-way)
6. [Untested and at risk](#6-untested-and-at-risk)
7. [Common tasks](#7-common-tasks)
8. [Testing on a Pi](#8-testing-on-a-pi)
9. [Debugging on the Pi](#9-debugging-on-the-pi)
10. [Merging upstream by hand](#10-merging-upstream-by-hand)
11. [Ideas not done yet](#11-ideas-not-done-yet)
12. [History](#12-history)

---

## 1. Status

As of 2026-12-20:

| | |
|---|---|
| Latest DUMB Star release | `2026.12.20.2`, built by the daily sync. Contains upstream `2026.12.19.1`. |
| Build | ✅ passes, 11 to 13 minutes |
| System partition use | 808 MB of 1,476 MB (576 MB free) |
| Upstream sync | ✅ runs with `SYNC_TOKEN`; the push path has not been used yet |
| On real hardware | ✅ **dashboard on HDMI works on a Pi 4** with `2026.12.18.4`: normal page, live DMR calls. He has never run a release newer than `2026.12.18.4`. After several hours the page was found half-loaded, twice; the wider fix is tested against the real dashboard in a container only. See [section 12](#12-history) |
| Target hardware | A friend's Pi 4 with an MMDVM dual HAT. Pi 3, 4 and 5 are supported. |

**Pick up here:** software drawing (default since `2026.12.21.1`) ran 28 hours
on his Pi 4 without a crash, but the page process grows about 17 MB an hour
(eighth report, [section 12](#12-history)). `kiosk.py` now starts a new one
every 24 hours. Waiting for him to install that release with **Upgrade
Pi-Star OS**; after a day, `cat kiosk.log` should show "browser page process
ended: terminated-by-api", then "page loaded".

**Scope (decided 2026-12-19):** a private build for one person, the friend
with the Pi 4. Fixes are for his use only. Don't report anything upstream or
to anyone else.

## 2. Accounts, repositories and secrets

| What | Where |
|---|---|
| This fork | https://github.com/d8abyte-dk/Pi-Star_OS (public; it must be, see below) |
| Upstream | https://github.com/MW0MWZ/Pi-Star_OS: Andy Taylor (MW0MWZ), sole maintainer |
| Upstream website and forum | https://www.pistar.uk/, https://forum.pistar.uk/ |
| Branches | `main` builds releases. `dumbstar/hdmi-kiosk` is where the work started and is the same as `main` as of the first release. |
| `SYNC_TOKEN` secret | Fine-grained personal access token limited to this fork, with **Contents: read/write** and **Workflows: read/write**. Used by `sync-upstream.yml`. When it expires, the sync fails and GitHub emails you: make a new token and replace the secret. |
| Local Git remotes | `origin` = this fork; `upstream` = MW0MWZ/Pi-Star_OS |

**Why the fork must be public:** `pistar-upgrade` on each hotspot downloads
`manifest.txt` and the rootfs from
`https://github.com/<fork>/releases/latest/download/` without logging in.

**Licensing:** the repository is GPL-2.0. Pi-Star's own terms, on its
website, allow free personal non-commercial use by licensed amateurs and
redistribution only **unmodified**. Treat DUMB Star as a personal build:
don't distribute it widely, advertise it, or take its problems to the
Pi-Star forum.

Related upstream projects, all by MW0MWZ:

| Repository / host | What it holds |
|---|---|
| `MW0MWZ/RasPINE`, `raspine.pistar.uk` | Alpine packages of the Raspberry Pi OS kernels and firmware (`raspios-kernel-v6/v7/v8`, `raspios-firmware`), `raspine-watchdog`, `raspine-netroute` |
| `MW0MWZ/MMDVM_APK` (`gh-pages` branch), `apk.pistar.uk` | The `pi-star` package (Pi-Star MCP dashboard and `pistar-splash`), `mmdvmhost`, and the `*clients` gateway packages. armhf and aarch64 indexes exist; there is no armv7 index. |

Pi-Star MCP is shipped as a compiled Go binary. We have not found public
source for it.

---

## 3. How upstream Pi-Star OS works

You need this to understand every DUMB Star decision. Upstream's
[README](../../README.md) has more detail.

### Image and partitions
- **Userland:** Alpine Linux 3.23, **armhf** (32-bit ARMv6, so every Pi model runs the same
  image), with OpenRC, BusyBox and musl.
- **Kernel and firmware:** Raspberry Pi OS's, from RasPINE. On the Pi 3,
  4 and 5 a 64-bit kernel (`kernel8.img`) runs the 32-bit userland.
- **Partitions:**
  - P1: FAT32 boot, 256 MB
  - P2: slot A, ext4, 1.5 GB
  - P3: slot B, ext4, 1.5 GB
  - P4: `/data`, ext4, grown to fill the card on first boot
- **The whole image** is built by `.github/workflows/build.yml` on GitHub
  Actions. It runs an `armhf` chroot under QEMU. There is no local build.

### Upgrades (A/B)
- `pistar-upgrade --install` downloads the new rootfs tarball, checks its
  SHA-256 and unpacks it into the slot that is **not** running. It then
  points `os_prefix` in `config.txt` at that slot and marks it `PENDING`
  in `/boot/firmware/slot.conf`. Pi-Star MCP's **Admin → Updates** button
  uses it too.
- Each slot has its own boot directory (`slotA/`, `slotB/`) holding its
  kernels, device trees and `cmdline.txt`. GPU firmware stays shared at
  the root of P1. **`config.txt` is shared and is not replaced by
  upgrades**: only the `os_prefix` line changes.
- After the reboot, `pistar-health-check` waits up to 2 minutes for MCP to
  answer `GET /api/system/metrics` over HTTPS and for the network to get
  an address. If both happen, it clears `PENDING`.
  `pistar-boot-watchdog` rolls back after 3 boots that stay `PENDING`.
- **Version format:** `YYYY.MM.DD.RR`, compared field by field. An upgrade
  is offered only if the release is newer than what is running.
- **Where upgrades come from:** `UPDATE_URL` in `/etc/pistar-os.conf`,
  which lives in the slot and so arrives with every upgrade.

### What survives upgrades
- `/data/home` → `/home`.
- Every `/data/etc/<dir>/` and `/data/var/lib/<dir>/` is bind-mounted
  over the same directory in the slot by `pistar-bindmounts`, **but only
  if that directory exists in the slot**.
- **Not persisted:** `/etc/init.d`, `/etc/runlevels`, `/etc/conf.d`,
  `/etc/crontabs`, `/etc/local.d`, and anything installed with `apk add`.
  A new slot is a clean copy of the release's rootfs.
- Alpine's `local` service (which runs `/etc/local.d/*.start`) is **not**
  enabled.
- Pi-Star MCP writes its scheduled jobs to `/etc/crontabs/root`.

### The HDMI screen in upstream
- `bootslot.sh` `make_cmdline` adds `quiet logo.nologo
  vt.global_cursor_default=0 consoleblank=0` to every slot's `cmdline.txt`.
- **`/usr/local/lib/pistar-os/graphical-boot`** is a marker file. When it
  exists, `pistar-splash` (boot runlevel) and Pi-Star MCP draw on the
  framebuffer on **tty7**. Without it, both leave the screen alone.
- `pistar-splash`, from the `pi-star` package, is a Go binary with the
  Pi-Star logo **compiled in** (a 1747×218 white PNG). Its modes are
  `logo|ready|hold|connect`. It cannot load another image.
- MCP draws the "connect here" screen. According to `pistar-splash`'s
  init script, MMDVM-Display may then take the screen over.
- tty1–6 have gettys; tty7 does not, so it is free for graphics.

### `config.txt` from `raspios-firmware`
It has one section per model:
- `[pi0]`, `[pi1]`, `[pi2]`, `[pi3]`, `[pi3+]`, `[pi02]`:
  `dtoverlay=vc4-fkms-v3d`, `gpu_mem=16`
- `[pi4]`, `[cm4]`, `[pi5]`, `[cm5]`: `dtoverlay=vc4-kms-v3d,noaudio`,
  `gpu_mem=64`

The firmware turns `vc4-kms-v3d` into `vc4-kms-v3d-pi4` or `-pi5` using
`overlays/overlay_map.dtb`. RasPINE's `raspios-firmware` ships that file
in `/boot/firmware/` instead (its `raspios-extract.sh` copies every `.dtb`
there), so a Pi 4 gets the Pi 0-3 overlay. That one needs `hdmi` and
`i2c2`, which the Pi 4 device tree does not have, so it cannot apply and
`vc4` and `v3d` stay disabled. Our build names the `-pi4` and `-pi5`
overlays in `config.txt` and fails if those four lines change upstream.
**Cards flashed before this fix keep the old `config.txt` through
upgrades**: edit the line by hand or reflash.

With that fix every model should have a DRM device, which `cage`/wlroots needs.

### What Alpine 3.23 offers on armhf
Checked on 2026-12-18.

- **Not available on armhf:** Chromium, Firefox, Firefox ESR, cog/WPE,
  surf, midori. All are available on armv7 and aarch64.
- **Available:** `webkit2gtk-4.1` (2.48, which ships `WebKit2-4.1.typelib`),
  `epiphany` (GTK4), `luakit`, `netsurf`, `cage`, `labwc`, `weston`,
  `sway`, `seatd`, `mesa-dri-gallium` (has `v3d_dri.so`, `vc4_dri.so` and
  `swrast`), `py3-gobject3`, `fbida-fbi`, `plymouth`, and BusyBox with the
  `fbsplash` applet.

---

## 4. What DUMB Star changes

Everything is marked **`DUMB Star`** in comments, so
`git diff upstream/main -- .github/workflows/build.yml` shows the full set.

### New files
| File | Role |
|---|---|
| `.github/README.md` | The fork's front page. GitHub shows it in place of the root `README.md`, which stays as upstream's so merges stay clean. |
| `docs/dumbstar/MAINTAINING.md` | This file |
| `CLAUDE.md` | Short briefing for AI assistants |
| `.gitattributes` | LF line endings everywhere. Scripts run on the Pi; CRLF would break them. |
| `.dumbstar/upstream-release` | Upstream release tag this tree includes (see [5.8](#58-upstream-release-is-a-file-not-a-tag)) |
| `.github/workflows/sync-upstream.yml` | Daily: merge each new upstream release, then start `build.yml` |
| `overlay/usr/share/dumbstar/splash.txt` | Splash text: line 1 is the title, line 2 the tagline |
| `overlay/etc/init.d/dumbstar-splash` | Boot runlevel, after `devfs`: `chvt 7`, quiet printk, clear `/dev/fb0` to black, then `busybox fbsplash` the PPM, centred using `/sys/class/graphics/fb0/virtual_size` |
| `overlay/etc/init.d/dumbstar-kiosk` | Default runlevel; `supervise-daemon`, `command_user=pi-star`, `respawn_max=0`, `respawn_delay=5`. Needs `seatd`, runs after `pistar-mcp`. Creates `/run/user/<uid>`. |
| `overlay/usr/local/lib/dumbstar/kiosk-session` | One session: reads `/etc/conf.d/dumbstar-kiosk`, then `~/.dumbstar-kiosk`; the `nokiosk` file on the boot partition and the memory check (both idle instead of exiting, so it is not restarted over and over); GPU or software choice; runs `cage -s -- python3 kiosk.py`; counts quick crashes in `$XDG_RUNTIME_DIR/dumbstar-kiosk.state` and gives up after four |
| `overlay/usr/local/lib/dumbstar/kiosk.py` | A GTK3 window holding a WebKit2 4.1 `WebView`, with no title bar; `cage` makes it fill the screen. Never call `window.fullscreen()` before the window is up: it crashes `cage` 0.2.1 (fixed in its master). TLS errors ignored; it only loads `KIOSK_URL`, normally `https://localhost/`. Retries every 5 s on load failure or web process crash. Ignores `NetworkError.CANCELLED`. |
| `overlay/etc/conf.d/dumbstar-kiosk` | Default settings. Users override in `/home/pi-star/.dumbstar-kiosk`, because `/etc/conf.d` is not persisted. |

### Changes to `build.yml`, in file order
1. Install build dependencies: adds `imagemagick` and `fonts-dejavu-core`
   on the runner.
2. Configure Alpine base system (the chroot script):
   - `apk add` cage, seatd, seatd-openrc, mesa-dri-gallium, mesa-egl,
     mesa-gbm, xkeyboard-config, webkit2gtk-4.1, python3, py3-gobject3,
     gsettings-desktop-schemas and font-dejavu
   - adds `pi-star` to the `seat`, `video` and `input` groups
3. New step, **Render the DUMB Star splash**: ImageMagick 6 `convert`
   turns `splash.txt` into `/tmp/dumbstar/splash.ppm`, 1200×400 white on
   black (DejaVu Sans Bold for the title, DejaVu Sans for the tagline),
   plus `splash.size` and `splash-preview.png`.
4. Apply Pi-Star OS overlay:
   - does **not** copy `graphical-boot`, and deletes it if present
   - `sed`s `UPDATE_URL` to `https://github.com/${{ github.repository }}/releases/latest/download`
   - copies the DUMB Star files
   - removes `runlevels/boot/pistar-splash`, which the `pi-star` package's
     post-install adds
   - links `dumbstar-splash` (boot), and `seatd` and `dumbstar-kiosk`
     (default)
   - fails the build if fewer than 150 MB are free on the slot
5. Configure boot partition: appends `[all]` and `disable_splash=1` to
   `config.txt`.
6. Create manifest: adds `UPSTREAM_RELEASE=` from
   `.dumbstar/upstream-release`.
7. Collect and upload: `splash-preview.png` becomes a release asset, and
   the release body mentions DUMB Star.

Everything else is upstream, including the version numbers, the quarterly
scheduled build, release pruning (keeps the newest 10 releases and tags)
and `download-badges.yml`.

---

## 5. Why it is built this way

Read this before "simplifying" anything. Each choice replaced an
alternative that was tried or considered.

### 5.1 A fork, not an add-on
- **Asking upstream** to add the feature: the request was declined as a
  "dumb" idea. That is the reason this fork exists.
- **A script to run after each upgrade:** it works, but A/B upgrades
  replace the whole slot, so the user would have to remember to re-run it
  every time.
- **A self-repairing cron job kept on `/data`:** this would need
  `/data/etc/crontabs`, but MCP rewrites `/etc/crontabs/root`, and we
  don't know whether it keeps lines it didn't write. Too fragile.
- **Putting `/etc/init.d` or `/etc/runlevels` on `/data`:** this would
  hide each new slot's own boot services. It is dangerous.
- **The chosen approach:** bake everything into the image, and point
  `UPDATE_URL` at this fork so every upgrade is a DUMB Star build.

### 5.2 WebKitGTK and `cage`, not Chromium
Chromium and Firefox don't exist for armhf. Switching the image to
aarch64 would mean re-checking that RasPINE ships aarch64 kernel packages
and that every upstream step works there, and would drop Pi 1, Pi 2 and
Zero support. Instead:
- `webkit2gtk-4.1` is available on armhf.
- `cage` is the smallest compositor that runs one app full-screen.
- Python with PyGObject is the smallest WebKit kiosk that is easy to
  read. Luakit and Epiphany both bring browser UI that would have to be
  hidden.
- `libudev-zero` stands in for `eudev-libs`. libinput asks
  libudev which devices are keyboards and mice. A udev daemon records
  that, and the image runs mdev instead, so `eudev-libs` cannot answer.
  libudev-zero works it out from sysfs. Switching the image to eudev instead would drop
  the `/etc/mdev.conf` rules that give `dialout` the HAT's serial port,
  I2C and SPI. The build adds `'!eudev-libs'` so apk swaps it out and
  keeps it out on upgrades. Shortcut: no `libudev-zero-helper` mdev hook,
  so a keyboard or mouse plugged in after boot is seen only after a
  reboot; add the hook if that matters.

### 5.3 Software-drawing fallback and the memory check
This is untested hardware, so the kiosk must never get stuck crashing:
- The default is `KIOSK_RENDERER=software` (since the seventh report). With
  `auto`, it switches to pixman/software drawing after two GPU sessions in
  a row die within 30 s.
- After four sessions in a row die within 30 s (any renderer), it gives
  up until the next boot. Each new `cage` session takes over whichever
  console is on screen, so a crash loop would keep stealing tty1 from
  anyone logging in. The first field report (Pi 4) was exactly that: black
  screen after the splash, then a slow login that failed.
- Boards under 900 MB of memory get the splash and nothing else.

### 5.4 Our own splash, not a patched `pistar-splash`
The logo is compiled into a closed Go binary, so patching it would break
with every package update. BusyBox `fbsplash` is already in the image,
draws once and exits, and reads a PPM. The text is rendered at **build
time**, so the Pi needs no font stack early in boot.

### 5.5 No `graphical-boot` marker
Without the marker, both `pistar-splash` and MCP's "connect here" screen
stay quiet, so the screen has one owner: our splash, then the kiosk. The
quiet `cmdline` does not depend on the marker; it comes from `bootslot.sh`.

### 5.6 `/etc/conf.d` defaults with an override in `~`
`/etc/conf.d` is replaced on every upgrade, while `/home` is on `/data`.
`kiosk-session` reads the defaults first, then `~/.dumbstar-kiosk`.

### 5.7 `.github/README.md`
Andy edits `README.md` often, and every edit would conflict with ours.
GitHub shows `.github/README.md` first.

### 5.8 `upstream-release` is a file, not a tag
The fork's own release tags use the same `YYYY.MM.DD.RR` format as
upstream's. The fork also inherited upstream's tags when it was created,
and pruning deletes old tags. `git describe` would mix them up, so the
sync records the upstream release in `.dumbstar/upstream-release`. It
fetches the upstream tag as `refs/upstream-tags/<tag>`, never into
`refs/tags`.

### 5.9 Merging upstream **release tags**, not `upstream/main`
Andy's releases are his tested points; his `main` between releases may
not be.

### 5.10 `SYNC_TOKEN`, not `GITHUB_TOKEN`
`GITHUB_TOKEN` cannot push changes to `.github/workflows/`, and upstream
changes `build.yml` often. `build.yml` has no push trigger, so the sync
starts it with `gh workflow run`.

---

## 6. Untested and at risk

### Not yet seen working on hardware
Check these on the first test boot.

- [x] (Pi 4) `busybox fbsplash` draws the PPM. The applet name is in Alpine's
  BusyBox binary but has not been run. Fallback: switch to
  `fbida-fbi` (`fbi -T 7 -d /dev/fb0 --noverbose -a`), which keeps
  running and must be killed when the kiosk starts.
- [ ] The splash is centred and not overwritten by console text.
- [x] On a Pi 4, `/dev/dri` exists and `lsmod` lists `vc4` (the overlay
  fix in `2026.12.18.3`). `cage` set the monitor to 1920x1080.
- [ ] With `libudev-zero`, libinput finds the keyboard and mouse, and
  MMDVMHost still opens the HAT's serial port. (Pi 4: `cage` finds the DRM
  card, and the dashboard shows DMR calls from the network.)
- [x] (Pi 4) After four quick crashes the kiosk idles and a console login
  works (on tty2).
- [ ] `nokiosk` on the boot partition keeps the kiosk off.
- [ ] Ctrl+Alt+F1 gives a login. On the Pi 4 it did not with
  `2026.12.18.2`; with `2026.12.18.3`, tty1 had a working login.
- [x] (Pi 4) `seatd` + `cage` start on tty7 as `pi-star`. On the Pi 4, `cage` run
  by hand as `pi-star` got its seat from `seatd`. Things to check:
  - `seatd`'s conf.d group setting
  - whether `supervise-daemon` passes the environment through
    (`kiosk-session` resets `HOME` and `XDG_RUNTIME_DIR` itself, just in
    case)
- [ ] WebKit on the GPU (v3d) on Pi 4/5; vc4 under fkms on Pi 3. (Pi 4: the
  page process crashes every 30-40 minutes, so software is the default.)
- [x] (Pi 4) Software drawing: 28 hours with no crash.
- [x] (Pi 4) `set_tls_errors_policy(IGNORE)` lets the self-signed dashboard
  load.
- [ ] A dashboard that comes back half-loaded reloads itself (all the cases
  in [section 12](#12-history), tested in a container).
- [ ] Keyboard and mouse, Ctrl+Alt+F1 and F7 (`cage -s`), and the
  keyboard layout (`XKB_DEFAULT_LAYOUT`).
- [ ] Speed and memory use on a Pi 3 with 1 GB.
- [ ] Pi 5 has two DRM cards (v3d and vc4); wlroots should pick the one
  that can drive a display.
- [ ] An upgrade from one DUMB Star release to the next through the
  dashboard. Reported as working on the Pi 4, but he may have pressed
  **Update Packages**, which never installs a DUMB Star release. The right
  button is **Upgrade Pi-Star OS**, then a reboot. The **Admin → Updates**
  page shows the running version and both slots; so does `pistar-slot-info`.
- [ ] The sync's **push**: the first real merge happens on the next
  upstream release.

### Things upstream could change that would break DUMB Star
| Upstream change | Effect | Where to fix |
|---|---|---|
| `graphical-boot` renamed, or another gate added | Pi-Star's splash or "connect here" screen fights the kiosk for tty7 | build.yml overlay step |
| `pistar-splash` added somewhere other than `runlevels/boot` | Two splashes | build.yml overlay step |
| `ALPINE_VERSION` raised (e.g. 3.24) | Package names could change (`webkit2gtk-4.1`, `py3-gobject3`) | build.yml `apk add`; check the Alpine index for armhf |
| Alpine drops `webkit2gtk-4.1` on armhf | Build fails at `apk add` | Consider aarch64 or `webkitgtk-6.0` (GTK4, `WebKit` 6.0 API) |
| Slots get smaller, or upstream grows | "left on the root slot" error | Look at what grew. You could drop `raspios-kernel-v6`/`v7`, but that ends Pi 1, 2 and Zero support. |
| MCP moves off port 443 or stops answering on `localhost` | Kiosk retries forever | `KIOSK_URL` |
| `UPDATE_URL` or `pistar-os.conf` format changes | Hotspots upgrade from upstream and lose DUMB Star | build.yml `sed` line |
| Big `build.yml` refactors | Sync merge conflicts | [Section 10](#10-merging-upstream-by-hand) |
| MMDVM-Display set to HDMI | Two programs drawing the screen | User setting; document it |

---

## 7. Common tasks

Rebuilding: **Actions → Build Pi-Star OS Image → Run workflow** on `main`,
or run this:

```powershell
& "C:\Program Files\GitHub CLI\gh.exe" workflow run build.yml --ref main --repo d8abyte-dk/Pi-Star_OS
```

A build takes about 13 minutes. Only `main` publishes a release. A release
is uploaded as a draft and then published, so a hotspot never sees a
half-uploaded one.

| Task | How |
|---|---|
| Change the splash text | Edit `overlay/usr/share/dumbstar/splash.txt` (2 lines), commit to `main`, rebuild, check `splash-preview.png` in the release. |
| Change the splash look (size, fonts, colours) | The **Render the DUMB Star splash** step in build.yml. Keep `splash.size` matching the `-size`, and keep the picture no wider than 1280. |
| Use an image instead of text | Commit a PNG and swap the render step for `convert logo.png -background black -gravity center -extent WxH -depth 8 ppm:...`, writing `WxH` to `splash.size`. |
| Change kiosk defaults | `overlay/etc/conf.d/dumbstar-kiosk`, and the same defaults at the top of `kiosk-session`. |
| Change browser behaviour | `kiosk.py`: WebKit2 **4.1** API (GTK3). Don't use `webkitgtk-6.0` names. |
| Add an Alpine package | The `apk add` block marked DUMB Star in build.yml. Check it exists for **armhf** in the 3.23 `main` or `community` index. |
| Run the upstream sync now | Actions → **Sync with upstream Pi-Star OS** → Run workflow (tick *force* to merge and rebuild anyway) |
| Renew `SYNC_TOKEN` | github.com/settings/personal-access-tokens, then the fork's **Settings → Secrets and variables → Actions** |
| See what DUMB Star changes compared with upstream | `git fetch upstream && git diff upstream/main...main` |

Shell scripts must stay POSIX `sh` (BusyBox ash) and use **LF** line
endings; `.gitattributes` enforces this on commit. Check them with
`bash -n <file>`, and `shellcheck` if available.

---

## 8. Testing on a Pi

Use a **spare** SD card and keep the working one.

1. Write `Pi-Star_OS-<version>.img.xz` with Raspberry Pi Imager or
   balenaEtcher.
2. Optionally put Wi-Fi in `pistar-config.txt` on the boot partition.
   Add `enable_ssh=true` if you want SSH for debugging.
3. Boot with HDMI, keyboard and mouse attached. Expected:
   - no rainbow square
   - the DUMB Star splash within seconds
   - the dashboard full-screen within about a minute
4. Click around, log in to admin, and try Ctrl+Alt+F1 / F7.
5. Reach the dashboard from another computer (`http://pi-star.local`).
6. **Upgrade test:** publish a second release (rebuild), then use **Admin →
   Updates** on the Pi. Afterwards, `pistar-slot-info` should show the new
   slot as active, not `PENDING`, and the kiosk should be back.
7. If you have other models, try a Pi 3 and a Pi 5. On a Pi Zero 2 W you
   should get the splash only.

Write what you find into [section 1](#1-status) and tick
[section 6](#6-untested-and-at-risk).

---

## 9. Debugging on the Pi

Get a console with **Ctrl+Alt+F1** and log in as `pi-star`, or use SSH if
it's on.

```sh
cat ~/kiosk.log                             # page loads, failures, crashes, hourly memory; survives reboots
rc-status                                   # are seatd, dumbstar-kiosk and pistar-mcp started?
rc-service dumbstar-kiosk status
grep dumbstar /var/log/messages             # each start and end, plus what cage and WebKit print
cat /run/user/$(id -u pi-star)/dumbstar-kiosk.state   # quick GPU crash count
cat /proc/meminfo | head -3
ls -l /dev/dri /dev/fb0
cat /sys/class/graphics/fb0/virtual_size
cat /etc/pistar-os.conf                     # UPDATE_URL should be this fork
pistar-slot-info                            # A/B slot state

# Try things by hand (stop the service first)
sudo rc-service dumbstar-kiosk stop
sudo rc-service dumbstar-splash restart     # redraw the splash
sudo -u pi-star env XDG_RUNTIME_DIR=/run/user/$(id -u pi-star) \
  LIBSEAT_BACKEND=seatd WLR_RENDERER=pixman cage -s -- python3 /usr/local/lib/dumbstar/kiosk.py
```

Turn the kiosk off without reflashing: put `KIOSK_ENABLED=no` in
`/home/pi-star/.dumbstar-kiosk` and run
`sudo rc-service dumbstar-kiosk restart`. Without logging in: put an
empty file named `nokiosk` (or `nokiosk.txt`) on the boot partition
from a PC, and boot. Delete it to turn the kiosk back on.

---

## 10. Merging upstream by hand

Do this when the sync fails with "conflicts with the DUMB Star changes".

```sh
git fetch --no-tags https://github.com/MW0MWZ/Pi-Star_OS.git "refs/tags/<release>:refs/upstream-tags/<release>"
git merge refs/upstream-tags/<release>
# Fix conflicts. Nearly always in build.yml: keep upstream's new lines AND
# every block marked "DUMB Star"
echo <release> > .dumbstar/upstream-release
git add -A && git commit
git push origin main
```

Then run the build and check its log for these lines:
- the `UPDATE_URL=` line (it must be this fork)
- the `df` line (at least 150 MB free)
- `pi-star: installed ...`

---

## 11. Ideas not done yet

- An **aarch64 build** for Pi 3, 4 and 5 only. It would make Chromium
  possible, but RasPINE aarch64 support is unverified.
- A **picture logo** instead of text (see [section 7](#7-common-tasks)).
- **Screen blanking or a night mode** for the kiosk. `consoleblank=0` is
  set upstream, and cage doesn't blank the screen.
- **Hiding the mouse pointer** when no mouse is plugged in.
- A **setting in MCP** to turn the kiosk on and off. This isn't possible
  without MCP's source; the `~/.dumbstar-kiosk` file is the workaround.
- **Moving existing upstream hotspots to DUMB Star in place**, without
  reflashing: point `UPDATE_URL` at this fork on the Pi and run
  `pistar-upgrade --install`. It should work in principle because
  `config.txt` is shared, except that `disable_splash=1` and the Pi 4/5
  overlay names would be missing, so the kiosk would stay black on a Pi 4
  or 5 until `config.txt` is edited. Untested.

---

## 12. History

- **2026-12-18:** The project started. Upstream Pi-Star OS and its build
  were studied, and alternatives were weighed ([section 5](#5-why-it-is-built-this-way)).
  The fork was created as `d8abyte-dk/Pi-Star_OS`:
  - `6a03200`: kiosk, splash, `UPDATE_URL`, sync workflow
  - `3e79ed0`: README

  First build `2026.12.18.1` passed (808 MB used on the slot). `SYNC_TOKEN`
  was added, and a manual sync run reported "up to date with
  2026.12.12.1". Not yet tested on hardware.
- **2026-12-18, first field report (Pi 4, MMDVM dual HAT):** black screen
  after the splash; a slow login on tty1 that failed. Suspected at the
  time: `cage` finds no screen without udev data, crashes, and is restarted
  every 5 s, each time taking over the console on screen. Changes:
  `libudev-zero` ([5.2](#52-webkitgtk-and-cage-not-chromium)), give up
  after four quick crashes ([5.3](#53-software-drawing-fallback-and-the-memory-check)),
  and the `nokiosk` boot-partition switch. Build `2026.12.18.2` passed:
  the `pi-star` step pulls in `eudev-libs`, and the kiosk step purges it
  and installs `libudev-zero` (807 MB used on the slot).
- **2026-12-18, second report (same Pi 4, `2026.12.18.2`):** login works
  and the kiosk gives up after four tries, but the screen is still black.
  Each try ended after 10-12 s, with GPU and software drawing alike: the
  time wlroots waits for a DRM device. Missing udev data was not the
  cause. The released image showed the misplaced `overlay_map.dtb`
  ([config.txt](#configtxt-from-raspios-firmware)). Fix: name the Pi 4 and
  Pi 5 overlays in `config.txt`, and send `cage`'s errors to syslog. A
  later photo confirmed the diagnosis: no `/dev/dri`, no `vc4` module,
  and `cage` reporting "Found 0 GPUs". Build `2026.12.18.3` (`1615ba2`)
  passed.
- **2026-12-18, third report (same Pi 4, `2026.12.18.3`):** the display
  driver works (`/dev/dri`, `vc4`, 1920x1080), and an arrow blinked a few
  times before the screen went black. Reproduced in an x86_64 Alpine 3.23
  container with `cage` on its headless backend: `window.fullscreen()`
  before the window is up aborts `cage` 0.2.1 with `Assertion failed:
  surface->initialized`. With `set_decorated(False)` instead, a test page
  filled the screen in both drawing modes, and the retry worked when the
  server started late. The same packages for armhf, under Docker's ARM
  emulation (`docker run --privileged --rm tonistiigi/binfmt --install
  arm`), gave the same crash and the same fixed picture. Build
  `2026.12.18.4` (`e23ab5a`) passed. Not covered: the Pi's GPU and the real
  dashboard page. Not yet confirmed on hardware.
- **2026-12-19, fourth report (same Pi 4, `2026.12.18.4`):** the dashboard
  works on HDMI. After several hours the screen showed the page with no
  logo, theme or live data: the HTML had arrived, but not its styles,
  scripts and images. `kiosk.py` only retried when the page itself failed.
  Reproduced in a container by dropping those connections during a reload;
  the old script stayed stuck, and the new one reloaded every 5 s until the
  page was complete, with no extra reloads for a missing image or failed
  polling. Why the page reloaded is not confirmed; MCP restarting for an
  update is the suspect (four `pi-star` packages came out that day).
  Build `2026.12.19.1` (`400d984`) passed. Not yet confirmed on hardware.
- **2026-12-19, fifth report (same Pi 4, `2026.12.19.1`):** upgrading from
  the dashboard works. The half-loaded page came back after several hours.
  This time the release's own rootfs was run in Docker (`docker import`, ARM
  emulation), so the kiosk could be tested against the real MCP:
  - MCP's page never reloads itself; only `kiosk.py` does, after a browser
    crash. A crash alone recovers cleanly.
  - While MCP starts, it answers **every** request with its "starting" page
    and status 200, also those for styles, scripts and images. Nothing
    counts as failed, so `2026.12.19.1` stayed stuck on a page that matches
    the photo (broken logo, Default Light, English, no readings).
  - A page can also stay half-loaded without ever reporting that it
    finished.

  `kiosk.py` now reloads after dropped connections, HTTP 5xx, a web page in
  place of a style, script or image, and a page still loading after 30 s.
  After 12 incomplete loads in a row it exits, so a new browser starts. Each
  case recovered in the container. Not proven: that this is what happens on
  the Pi, and what crashes or reloads the browser there. With GPU drawing,
  WebKitWebProcess grew from 511 to 528 MB in 8 minutes; with software
  drawing it stayed flat. Too short to call a leak. `~/kiosk.log` was added
  to find out.
  Build `2026.12.20.1` (`a186e53`) passed. Not yet confirmed on hardware.
- **2026-12-20, sixth report (same Pi 4, no `kiosk.log`, so not yet on
  `2026.12.20.1`):** `/var/log/messages` shows `mmap of bo 60798 (... size
  4096) failed` at 07:32, 08:41, 09:52 and 11:11. The text is in Mesa's
  driver (`libgallium`, 25.2.7). `cage` kept running, so it is WebKit's page
  process that dies, and `kiosk.py` then reloads the page: this is what
  starts the half-loaded screen. Likely cause: GPU buffers of 4 KB pile up,
  each one mapped, until the process reaches the kernel's default limit of
  65,530 mappings (the image does not change `vm.max_map_count`). Suspected
  source: the Christmas theme's constant animation. Neither is proven; there
  is no Pi GPU to test on here. Software drawing is no way out for that
  theme: 108% of a desktop PC core at 1280x720, against 10% with Default
  Light. If he wants to keep the theme: raise `vm.max_map_count` and start a
  new page process every few hours.
- **2026-12-20, correction:** the Updates page on his Pi says
  `2026.12.18.4`. The fourth, fifth and sixth reports are all from that
  release; the fifth entry's "upgrading works" and "`2026.12.19.1`" are wrong.
- **2026-12-20/21, seventh report (Pi 4, upgraded with "Upgrade Pi-Star OS",
  not on the Christmas theme):** `kiosk.log` on GPU drawing: the page process
  crashed at 13:15, 13:47, 14:26, 15:03 and 15:44 and the page was back 8-18 s
  later each time, so the half-loaded fixes work. The theme was not the
  cause. With `KIOSK_RENDERER=software` in `~/.dumbstar-kiosk`: no crash from
  15:57 to 02:57 (11 hours). Free memory stayed about 3.3-3.5 GB;
  WebKitWebProcess grew from 177 to 330 MB (about 15 MB an hour). Software
  drawing made the default (`69f598f`); build `2026.12.21.1` passed. Not yet
  run on his Pi: he keeps his own setting, so he needs no upgrade.
- **2026-12-22, eighth report (Pi 4, software drawing):** no crash from
  12-21 03:45 to 12-22 07:46 (28 hours). WebKitWebProcess grew steadily from
  176 to 628 MB in 27 hours (about 17 MB an hour) and free memory fell from
  3510 to 3057 MB, so about a week is left before it runs out. Whether the
  dashboard page or WebKit leaks is not known. `kiosk.py` now ends the page
  process every 24 hours (`REFRESH_SECONDS`) and the crash recovery loads the
  page in a new one. In the container, with a short interval, the page was
  back 5 s later each time.
