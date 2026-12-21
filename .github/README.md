# DUMB Star

> **In a world where AI exists we should always embrace dumb ideas.**

DUMB Star is [Pi-Star OS](https://github.com/MW0MWZ/Pi-Star_OS) that also
shows its dashboard on the **monitor plugged into the Pi**. You can plug a
monitor, keyboard and mouse into the hotspot and use the dashboard right
there. The web dashboard works exactly as before, so every other computer on
the network still reaches it the usual way.

It is a fork of Andy Taylor's (MW0MWZ) Pi-Star OS. Everything that makes
Pi-Star OS good is untouched: the radio software, the dashboard, A/B
upgrades with automatic rollback, settings kept on `/data`, and setup from
`pistar-config.txt`.

---

## Why this exists

A Pi-Star user had a Raspberry Pi with its own monitor, keyboard and mouse.
They wanted the dashboard on that screen instead of having to open it from
another computer. The idea was turned down upstream as a dumb one.

This fork exists because **no idea is dumb if someone will use it.** Someone
asked for this, and someone will use it every day.

People who make things should listen to their users before passing
judgement. A feature request is a person telling you how they actually use
what you built. Turning it down is fair. Calling it dumb is not.

And it matters more now than it used to. AI can help people build almost
anything, so a user who is told no can build it themselves. That is how
this fork came about. If you won't embrace the "dumb" ideas, your users
will build them without you.

So: DUMB Star. Proudly.

---

## What it does

| | Pi-Star OS | DUMB Star |
|---|---|---|
| Web dashboard from other computers | ✅ | ✅ unchanged |
| Dashboard on the Pi's own HDMI monitor | ❌ boot logo and a "connect here" screen | ✅ full-screen, with keyboard and mouse |
| Boot splash | Pi-Star logo | Text: *DUMB Star. In a world where AI exists we should always embrace dumb ideas.* |
| Raspberry Pi rainbow square at power-on | shown | hidden |
| Upgrades from the dashboard | from Pi-Star OS releases | from **this fork's** releases (each one a DUMB Star build) |
| New upstream releases | — | merged and built automatically, daily |

What you see on the monitor:

1. Power on: a black screen, then the DUMB Star splash within a second or two.
2. The splash stays while the hotspot boots.
3. Once the dashboard is running, it fills the screen. Click, type and log in
   to the admin pages as you would in a browser.
4. **Ctrl+Alt+F1** opens a text console. **Ctrl+Alt+F7** goes back to the
   dashboard.

### Which Raspberry Pi

| Model | Dashboard on the monitor |
|---|---|
| Pi 5 | ✅ |
| Pi 4 / Pi 400 | ✅ |
| Pi 3 / 3B+ | ✅ slower (1 GB, older GPU driver) |
| Pi Zero 2 W, Pi 1, Pi 2 | ❌ under 900 MB of memory. The splash still shows and the web dashboard works as normal. |

The same image works on every model. It checks the board and turns the
dashboard display off where there is not enough memory.

---

## Setup

There are two parts:

- **Part A**: set up the fork on GitHub, which builds the images. You do
  this once.
- **Part B**: put DUMB Star on a Raspberry Pi.

If someone has already done Part A and published a release, skip to Part B.

### Part A: Set up the fork on GitHub (once)

You need a GitHub account. Everything runs on GitHub Actions, so you need
nothing installed.

1. **Fork the repository.** Open
   [MW0MWZ/Pi-Star_OS](https://github.com/MW0MWZ/Pi-Star_OS) and click
   **Fork**. Keep the name `Pi-Star_OS`.
2. **Put the DUMB Star changes on `main`** of your fork. Releases are only
   built from `main`.
3. **Turn on Actions.** In your fork, open the **Actions** tab and click
   **I understand my workflows, go ahead and enable them**. Forks start
   with Actions off.
4. **Create a token for the upstream sync.**
   1. Open GitHub **Settings → Developer settings → Personal access
      tokens → Fine-grained tokens → Generate new token**.
   2. **Repository access:** *Only select repositories*, then pick your fork.
   3. **Permissions:** *Contents*: Read and write. *Workflows*: Read and
      write.
   4. Copy the token.

   The token is needed because GitHub's built-in Actions token cannot
   push changes to workflow files, and upstream changes `build.yml` often.
5. **Save the token as a secret.** In your fork, open **Settings → Secrets
   and variables → Actions → New repository secret**. Name it `SYNC_TOKEN`
   and paste the token.
6. **Build the first image.** Open **Actions → Build Pi-Star OS Image → Run
   workflow** on `main`. A build takes roughly 30–60 minutes.
7. **Check the release.** Open the fork's **Releases** page. The new
   release has:
   - `Pi-Star_OS-<version>.img.xz`: the image you write to an SD card
   - `Pi-Star_OS-<version>.rootfs.tar.xz`: used by upgrades
   - `splash-preview.png`: what the splash looks like
   - `manifest.txt` and `.sha256` checksums

   If the build fails, open the failed run in **Actions** and read the
   step that failed.

> **Releases must be public.** Hotspots download upgrades without logging
> in, so the fork's releases have to be reachable by anyone.
> Pi-Star's terms allow passing the image on only unmodified, so this is a
> personal build. Don't hand it out or advertise it.

### Part B: Put DUMB Star on a Raspberry Pi

You need:
- a Raspberry Pi (a Pi 3, 4 or 5 for the dashboard on the monitor)
- a microSD card of 4 GB or more. Use a **spare** card for the first try,
  and keep your current one as a backup.
- the hotspot's modem board, a monitor (HDMI), a keyboard and a mouse

1. **Download** `Pi-Star_OS-<version>.img.xz` from the fork's latest
   release.
2. **Write it to the SD card** with
   [Raspberry Pi Imager](https://www.raspberrypi.com/software/) (**Choose
   OS → Use custom**, pick the `.img.xz`) or
   [balenaEtcher](https://etcher.balena.io/). Both take the `.img.xz` as
   it is.

   Do **not** use Win32DiskImager: it cannot read `.xz` files and leaves
   an unbootable card.

   Imager may offer *OS customisation* (Wi-Fi, user and so on). Skip it:
   Pi-Star uses its own settings file, described in the next step.
3. **Optional: set up Wi-Fi before first boot.** Skip this if the Pi is on
   Ethernet. Open the card's boot partition on your computer, copy
   `pistar-config.txt.sample` to `pistar-config.txt`, and fill in:
   ```ini
   wifi_ssid=YourNetwork
   wifi_password=YourPassword
   wifi_country=US
   user_password=SomethingBetterThanRaspberry
   ```
   The file is read once at boot and then deleted, so the password does not
   stay on the card.
4. **Boot.** Put the card in the Pi, connect the monitor, keyboard, mouse
   and network, and power on. You should see the DUMB Star splash, then the
   dashboard. The first boot takes longer while the card is expanded.
5. **Set up Pi-Star.** Use the dashboard, either on the monitor or from
   another computer at `http://pi-star.local`, and follow the setup wizard.
   - Username: `pi-star`
   - Password: `raspberry`, or the one you set. **Change it** during setup.
   - SSH is off. Turn it on under **Security** if you want it.

### Upgrades

Upgrade the way you always would: in the dashboard, **Admin → Updates →
Upgrade Pi-Star OS**. The upgrade comes from this fork, so the dashboard
display and splash come with it. If the new version fails to start, the Pi
goes back to the previous one by itself after a few failed boots.

To move an existing Pi-Star OS hotspot to DUMB Star, flash a new card as in
Part B. A card that was set up with upstream Pi-Star OS keeps upgrading
from upstream.

### Keeping up with Pi-Star OS

**Sync with upstream Pi-Star OS** runs every day. When Andy publishes a new
Pi-Star OS release, it:

1. merges that release into `main`,
2. records it in `.dumbstar/upstream-release`,
3. starts a new build, so hotspots see the upgrade a little later.

If his changes clash with the DUMB Star ones, the run fails, nothing is
built, and GitHub emails you. To fix it:

```sh
git fetch https://github.com/MW0MWZ/Pi-Star_OS.git refs/tags/<release>
git merge FETCH_HEAD      # fix the conflicts, then commit
echo <release> > .dumbstar/upstream-release
git commit -am "DUMB Star: now includes upstream <release>"
git push
```

Then run **Build Pi-Star OS Image**.

You can also run the sync by hand: **Actions → Sync with upstream Pi-Star
OS → Run workflow**. Tick *force* to rebuild even when nothing is new.

---

## Settings

The defaults are in `/etc/conf.d/dumbstar-kiosk`. That file is replaced by
every upgrade, so put your changes in **`/home/pi-star/.dumbstar-kiosk`**
instead, in the same format. `/home` lives on `/data` and survives upgrades.

```sh
KIOSK_ENABLED=yes          # no = leave the monitor on the splash
KIOSK_URL=https://localhost/
KIOSK_MIN_MEM_MB=900       # boards with less memory skip the dashboard display
KIOSK_RENDERER=software    # software | auto | gpu (GPU drawing crashed on the Pi 4)
KIOSK_KEYMAP=us            # keyboard layout: us, gb, de, ...
```

Apply a change with `sudo rc-service dumbstar-kiosk restart`, or reboot.

### Changing the splash text

Edit [`overlay/usr/share/dumbstar/splash.txt`](../overlay/usr/share/dumbstar/splash.txt).
Line 1 is the big title and line 2 is the smaller line under it. Commit to
`main`, then run **Build Pi-Star OS Image**. Check `splash-preview.png` in
the release, then upgrade the hotspot.

---

## Troubleshooting

| Problem | What to do |
|---|---|
| Monitor stays on the splash | Wait a minute after boot. Then, on the console (Ctrl+Alt+F1), run `rc-service dumbstar-kiosk status` and `grep dumbstar-kiosk /var/log/messages`. On a Pi Zero, 1 or 2 this is expected (not enough memory). |
| Dashboard comes back plain, with no logo or live data | It should reload itself within a minute. If it does not, restart the Pi, log in and run `cat kiosk.log`: it shows what failed. |
| Dashboard display is slow | Set `KIOSK_RENDERER=gpu` (or `auto`) in `~/.dumbstar-kiosk` and restart the service. On the Pi 4 the GPU path crashed the page every 30-40 minutes. |
| Wrong keyboard layout | Set `KIOSK_KEYMAP` (for example `gb`) in `~/.dumbstar-kiosk`. |
| The screen flickers between two pictures | MMDVM-Display may be set to drive the HDMI screen. Use a Nextion or OLED display for it, or none. |
| Need a terminal on the Pi | Ctrl+Alt+F1, then log in as `pi-star`. Ctrl+Alt+F7 goes back. |
| Black screen after the splash, or the console login is slow and fails | The dashboard display kept crashing. It now gives up after four tries: press Ctrl+Alt+F1 and log in; `grep dumbstar-kiosk /var/log/messages` shows why. On a Pi 4 or 5 flashed with `2026.12.18.2` or older, open `config.txt` on the boot partition and, under `[pi4]` or `[pi5]`, change `vc4-kms-v3d` to `vc4-kms-v3d-pi4` or `vc4-kms-v3d-pi5`. Upgrades do not change this file. To keep the display off, see the next row. |
| Want the monitor off entirely | Set `KIOSK_ENABLED=no`. The splash stays up. Or, from a PC, put an empty file named `nokiosk` on the boot partition (delete it to turn the display back on). |
| Build failed: "left on the root slot" | The added software no longer fits the 1.5 GB system partition. Open an issue. |
| Wi-Fi, SSH, recovery, rollback | Same as Pi-Star OS. See the upstream [README](../README.md). |

---

## How it works

Pi-Star OS is Alpine Linux with the Raspberry Pi OS kernel. It has two
system partitions (A and B) for upgrades and a `/data` partition for
settings. DUMB Star adds:

| File | What it does |
|---|---|
| [`overlay/etc/init.d/dumbstar-splash`](../overlay/etc/init.d/dumbstar-splash) | Early boot: switches to the graphics console (tty7), clears it to black and draws the splash centred, with BusyBox `fbsplash` |
| [`overlay/etc/init.d/dumbstar-kiosk`](../overlay/etc/init.d/dumbstar-kiosk) | Runs the dashboard display as the `pi-star` user once the dashboard is up, and restarts it if it stops |
| [`overlay/usr/local/lib/dumbstar/kiosk-session`](../overlay/usr/local/lib/dumbstar/kiosk-session) | One run: reads the settings, checks memory, picks GPU or software drawing, starts `cage` |
| [`overlay/usr/local/lib/dumbstar/kiosk.py`](../overlay/usr/local/lib/dumbstar/kiosk.py) | The full-screen WebKitGTK window. It accepts the dashboard's self-signed certificate (it only loads `localhost`) and retries until the dashboard answers. |
| [`overlay/etc/conf.d/dumbstar-kiosk`](../overlay/etc/conf.d/dumbstar-kiosk) | Default settings |
| [`overlay/usr/share/dumbstar/splash.txt`](../overlay/usr/share/dumbstar/splash.txt) | The splash text, turned into a picture at build time |
| [`.github/workflows/sync-upstream.yml`](workflows/sync-upstream.yml) | The daily upstream sync |
| [`.dumbstar/upstream-release`](../.dumbstar/upstream-release) | Which upstream release this build includes |
| [`.github/workflows/build.yml`](workflows/build.yml) | The upstream build, with each DUMB Star change marked `DUMB Star` |
| [`docs/dumbstar/MAINTAINING.md`](../docs/dumbstar/MAINTAINING.md) | Maintainer guide: status, internals, decisions, how-tos |
| [`CLAUDE.md`](../CLAUDE.md) | Briefing for AI assistants |

In the build, DUMB Star:
- installs `cage`, `seatd`, Mesa (GPU drivers), `webkit2gtk-4.1`, Python and
  fonts
- renders the splash text with ImageMagick
- leaves out Pi-Star's `graphical-boot` file and boot splash, so Pi-Star's
  own splash and "connect here" screen stay off
- points `UPDATE_URL` in `/etc/pistar-os.conf` at this fork's releases
- adds `disable_splash=1` to `config.txt`, and names the Pi 4 and Pi 5
  display overlays there
- fails the build if the system partition would have less than 150 MB free

This file lives in `.github/README.md`, so GitHub shows it on the fork's
front page while upstream's own [README.md](../README.md) stays untouched.
That way, Andy's README updates merge cleanly.

### Working on DUMB Star

The **[maintainer guide](../docs/dumbstar/MAINTAINING.md)** covers:
- the current status and what still needs testing on real hardware
- how upstream Pi-Star OS works inside
- why each design choice was made, and which alternatives were rejected
- how to change things, test on a Pi, debug, and merge upstream by hand

[`CLAUDE.md`](../CLAUDE.md) is a short briefing for AI assistants working
in this repository.

---

## Credits and licence

- **Pi-Star OS** and Pi-Star MCP: Andy Taylor (MW0MWZ). Everything here
  rests on his work. Thank you, even though you thought this one was dumb.
- **RasPINE** for the kernel and firmware packages, **Alpine Linux** for the
  userland, and the **MMDVM** projects (G4KLX and others) for the radio
  software.

This repository is GPL-2.0, like upstream. The Pi-Star OS image also comes
with Pi-Star's own terms of use: free for licensed amateurs, for personal,
non-commercial use. DUMB Star is not affiliated with, or endorsed by,
Pi-Star or MW0MWZ. Please don't take DUMB Star problems to the Pi-Star
forum.
