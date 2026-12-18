# DUMB Star

> In a world where AI exists we should always embrace dumb ideas.

DUMB Star is Pi-Star OS (from [MW0MWZ/Pi-Star_OS](https://github.com/MW0MWZ/Pi-Star_OS))
with two changes:

1. **The dashboard on the HDMI monitor.** A full-screen browser window shows
   Pi-Star MCP on a monitor plugged into the Pi, and the keyboard and mouse
   work in it. The web dashboard is unchanged: other computers reach it
   exactly as before.
2. **A text boot splash** in place of the Pi-Star logo.

Everything else, including A/B upgrades, rollback, `/data` and
`pistar-config.txt`, is upstream Pi-Star OS. Upgrades come from **this**
repository's releases, so each upgrade is a DUMB Star build.

This is a personal build. Pi-Star's terms allow passing the image on only
unmodified, so do not hand it out or advertise it.

## Which Pi

| Model | Dashboard on HDMI |
|---|---|
| Pi 4, Pi 5 | Yes |
| Pi 3 / 3B+ | Yes, slower (1 GB, older GPU driver) |
| Zero 2 W, Pi 1, Pi 2 | No: under 900 MB of memory. The splash still shows and the web dashboard works. |

## What is where

| File | What it does |
|---|---|
| `overlay/usr/share/dumbstar/splash.txt` | The splash text: line 1 is the title, line 2 the tagline. Rendered to a picture when the image is built. |
| `overlay/etc/init.d/dumbstar-splash` | Boot service: black screen, splash centred, on tty7 |
| `overlay/etc/init.d/dumbstar-kiosk` | Service: runs the kiosk as `pi-star`, restarting it if it stops |
| `overlay/usr/local/lib/dumbstar/kiosk-session` | One kiosk run: memory check, GPU or software drawing, `cage` |
| `overlay/usr/local/lib/dumbstar/kiosk.py` | The full-screen WebKitGTK window on the dashboard |
| `overlay/etc/conf.d/dumbstar-kiosk` | Kiosk settings (defaults) |
| `.dumbstar/upstream-release` | The upstream release this build includes |
| `.github/workflows/sync-upstream.yml` | Merges each new upstream release and builds a new image |

The changes to `.github/workflows/build.yml` are marked `DUMB Star`.

Pi-Star's own splash and its "connect here" screen are switched off: this
build ships no `graphical-boot` file, and `pistar-splash` is taken out of the
boot runlevel.

## Changing the splash text

Edit `overlay/usr/share/dumbstar/splash.txt`, commit to `main` and run
**Build Pi-Star OS Image**. Each release includes `splash-preview.png`, so
you can check the result before upgrading.

## Kiosk settings

Defaults are in `/etc/conf.d/dumbstar-kiosk`. That file is replaced by
every upgrade, so put changes in `/home/pi-star/.dumbstar-kiosk` instead,
in the same format. `/home` lives on `/data` and survives upgrades.

```sh
KIOSK_ENABLED=yes          # no = leave the screen on the splash
KIOSK_URL=https://localhost/
KIOSK_MIN_MEM_MB=900
KIOSK_RENDERER=auto        # auto | gpu | software
KIOSK_KEYMAP=us            # gb, de, ...
```

Then run `sudo rc-service dumbstar-kiosk restart`.

- **Ctrl+Alt+F1** gives a text console; **Ctrl+Alt+F7** goes back to the dashboard.
- Logs: `grep dumbstar-kiosk /var/log/messages`
- With `KIOSK_RENDERER=auto`, two GPU sessions in a row that die within
  30 seconds switch to software drawing until the next boot.
- If MMDVM-Display is set to drive the HDMI screen, it competes with the
  kiosk for it. Use a Nextion or OLED display for MMDVM-Display, or none.

## Setting up the fork

1. Fork MW0MWZ/Pi-Star_OS on GitHub, push this branch, and make it `main`.
2. **Actions** tab: turn workflows on (forks start with them off).
3. Create a fine-grained personal access token for the fork with
   *Contents: read and write* and *Workflows: read and write*. Save it as
   the repository secret `SYNC_TOKEN`.
4. Run **Build Pi-Star OS Image**. Only `main` publishes releases.
5. Flash `Pi-Star_OS-<version>.img.xz` from the fork's release, as in the
   README. From then on, upgrade from the dashboard as usual.

**Sync with upstream Pi-Star OS** runs daily. When Andy publishes a new
release, it merges that release and builds a new image. If his changes
conflict with these, the run fails and nothing is built: merge by hand,
update `.dumbstar/upstream-release`, and run the build.
