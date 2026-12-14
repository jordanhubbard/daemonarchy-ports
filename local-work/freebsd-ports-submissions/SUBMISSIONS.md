# FreeBSD ports submissions: standalone Omarchy-related ports

These are the standalone new ports from the `omarchy` branch of jordanhubbard/freebsd-ports. None depends on another port in this set or on `x11-wm/omarchy`, so each can be reviewed and committed on its own. Every `.diff` here adds one port against current upstream `main` (`c515a95b286e`, 2026-10-01) plus its single `SUBDIR` line in the category Makefile, and applies with `git apply` from the root of a ports tree. `ALL-standalone-ports.diff` adds all 19 at once (137 files, 19 SUBDIR lines) for a single branch or PR; use it rather than applying the per-port diffs one after another, because two pairs (editors/omarchy-nvim and editors/omawrite, x11/owe and x11/owe-lockfeed) add adjacent SUBDIR lines and the second of each pair will not apply on top of the first. `git apply` reports trailing-whitespace warnings for the blank context lines inside the ports' own files/patch-* files; those are expected and harmless.

All 19 ports passed `poudriere testport` (stage-qa, check-plist, package, install/deinstall) on 2026-10-01 in a clean FreeBSD 16.0-CURRENT amd64 jail (`16amd64`), with dependencies taken from the official `latest` package set where versions matched. Logs are on freebsd.local under the paths given per port. `portlint -AC` and `portclippy` report nothing beyond the maintainer warning noted below.

## How to submit

- GitHub: the freebsd/freebsd-ports mirror accepts pull requests that committers land; build a branch from `ALL-standalone-ports.diff`.
- Bugzilla (the traditional route for new ports): https://bugs.freebsd.org/bugzilla/ → New → "Ports & Packages" → component "Individual Port(s)". Use the summary line given for each port, paste the description, and attach the `.diff`. One PR per port keeps reviews independent; mention related PRs in "See Also".
- Phabricator (https://reviews.freebsd.org): `arc diff` from a branch carrying the port, or upload the `.diff` through the web UI ("Differential" → "Create Diff"), adding the `ports` group as reviewers.

## Decisions for you before submitting

- **Maintainer.** Every port keeps `MAINTAINER=ports@FreeBSD.org` as instructed. portlint warns that new ports should not be maintained by ports@, and reviewers usually ask for a named maintainer; be ready to name one (your address or a volunteer's) if they do.
- **Omarchy-family apps now or later.** The first ten (fonts, usage, tobi-try, tzupdate, udiskie, lazydocker, herdr, cliamp, ttfx, hyprland-preview-share-picker) are general tools useful on any desktop. The other nine (omacalc, omacut, omawrite, omarchy-nvim, omasnap, tensaku, owe, owe-lockfeed, aether) are built for the Omarchy desktop; they build and install on their own, but reviewers may prefer to see them alongside `x11-wm/omarchy`. Submitting the ten general tools first is the easier path.
- **aether's npm distfile.** See the aether section.

## Generic tools

### x11-fonts/ia-writer-fonts

- Summary: `[NEW PORT] x11-fonts/ia-writer-fonts: Typefaces of iA Writer: Mono, Duo, Quattro and Duospace`
- Diff: `x11-fonts_ia-writer-fonts.diff`
- WWW: https://github.com/iaolo/iA-Fonts
- License: OFL11
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_08h06m13s`)
- Description: The iA Writer typefaces are the fonts of the iA Writer text editor, derived from IBM Plex and released under the SIL Open Font License: iA Writer Mono (monospaced), iA Writer Duo (duospaced: m, w, M, W get 150% width), iA Writer Quattro (quattrospaced proportional face for prose), and iA Writer Duospace (the original duospaced face, kept from the last upstream revision that shipped it). This port installs the static TrueType variants of each family.

### devel/usage

- Summary: `[NEW PORT] devel/usage: Specification and toolkit for CLI argument parsing and completions`
- Diff: `devel_usage.diff`
- WWW: https://usage.jdx.dev/
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_08h06m52s`)
- Description: Usage is a specification for defining the arguments, flags, and subcommands of command-line tools in KDL. The usage CLI reads such specs to generate shell completions for bash, zsh, fish, and PowerShell, as well as manpages, Markdown documentation, and SDKs, and can run scripts that embed their own usage spec. It is used by tools such as mise (sysutils/mise).
- Notes: Rust (USES=cargo).

### devel/tobi-try

- Summary: `[NEW PORT] devel/tobi-try: Fresh directories for every vibe`
- Diff: `devel_tobi-try.diff`
- WWW: https://github.com/tobi/try
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_08h22m44s`)
- Description: try is a small Ruby tool for managing throwaway experiment directories. It creates date-prefixed directories under a single root (~/src/tries by default), and offers an interactive fuzzy finder, ranked by name and recency, to jump back into them. A shell function installed with "try init" lets the selector change the current directory of the shell.
- Notes: Named `tobi-try` because upstream's name is generic. `sysutils/try-rs` (already in the tree) is a separate Rust reimplementation by another author; it installs `bin/try-rs`, so there is no file conflict with this port's `bin/try`.

### sysutils/tzupdate

- Summary: `[NEW PORT] sysutils/tzupdate: Set the system timezone based on IP geolocation`
- Diff: `sysutils_tzupdate.diff`
- WWW: https://github.com/cdown/tzupdate
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_08h23m22s`)
- Description: tzupdate looks up the geographical location of the current public IP address using IP geolocation services, and sets the system timezone to match by pointing /etc/localtime at the corresponding zoneinfo file and recording the zone name in /var/db/zoneinfo, as tzsetup(8) does. It can also print the detected timezone without changing anything.
- Notes: Rust (USES=cargo). The port carries FreeBSD patches: src/file.rs replaces Linux-only file metadata calls (and copes with a missing /etc/localtime on UTC systems), and src/main.rs records the zone name in /var/db/zoneinfo as tzsetup(8) does.

### sysutils/udiskie

- Summary: `[NEW PORT] sysutils/udiskie: Removable disk automounter using the UDisks2 D-Bus API`
- Diff: `sysutils_udiskie.diff`
- WWW: https://github.com/coldfix/udiskie
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_08h28m15s`)
- Description: udiskie is a UDisks2 front-end that automatically mounts removable media when it is inserted. It provides a tray icon, desktop notifications, password prompts for encrypted devices, and the udiskie-mount, udiskie-umount and udiskie-info command line tools. On FreeBSD the UDisks2 D-Bus service is provided by sysutils/bsdisks.

### sysutils/lazydocker

- Summary: `[NEW PORT] sysutils/lazydocker: Terminal UI for both docker and docker-compose`
- Diff: `sysutils_lazydocker.diff`
- WWW: https://github.com/jesseduffield/lazydocker
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_09h12m12s`)
- Description: lazydocker is a simple terminal user interface for managing Docker and docker-compose. It shows containers, images, volumes and services in one window, streams their logs and stats, and lets you restart, stop, remove or attach to them with single keystrokes instead of remembering long docker command lines.
- Notes: Go (USES=go:modules). Useful with a remote Docker host or sysutils/docker on FreeBSD.

### sysutils/herdr

- Summary: `[NEW PORT] sysutils/herdr: Terminal workspace manager for AI coding agents`
- Diff: `sysutils_herdr.diff`
- WWW: https://github.com/herdrdev/herdr
- License: APACHE20
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_09h13m23s`)
- Description: Herdr is a terminal workspace manager for AI coding agents. It runs agents such as Claude Code, Codex, and others in panes of a persistent server session that clients attach to and detach from, detects which agent is running in each pane and whether it is working, waiting, or done, and notifies you when an agent needs attention. Terminal emulation is provided by the vendored libghostty-vt library.
- Notes: Rust plus Zig (USES=cargo zig); Zig builds the vendored libghostty-vt. The port carries FreeBSD patches to herdr itself: a FreeBSD platform module, the build script, plugin paths, and the self-updater.

### audio/cliamp

- Summary: `[NEW PORT] audio/cliamp: Retro terminal music player inspired by Winamp 2.x`
- Diff: `audio_cliamp.diff`
- WWW: https://github.com/bjarneo/cliamp
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_09h37m40s`)
- Description: cliamp is a retro terminal music player inspired by Winamp 2.x. It plays local files, internet radio streams, podcasts and online services (YouTube, SoundCloud, Spotify, Navidrome, Jellyfin, Plex and more), and offers a spectrum visualizer, a parametric equalizer and a playlist manager. It exposes an MPRIS D-Bus interface for desktop media keys. Audio is played through ALSA, which on FreeBSD is routed to OSS by audio/alsa-plugins.
- Notes: Go (USES=go:1.26+,modules). portlint suggests desktop-file-utils for ports installing `.desktop` files with `MimeType=`; cliamp.desktop has no MimeType, so it is not needed.

### misc/ttfx

- Summary: `[NEW PORT] misc/ttfx: Terminal text effects, a Rust port of terminaltexteffects`
- Diff: `misc_ttfx.diff`
- WWW: https://github.com/omacom/ttfx
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_09h43m40s`)
- Description: ttfx renders terminal text effects (decrypt, beams, matrix, and many more) from text piped on standard input. It is a Rust port of TerminalTextEffects (TTE) shipped as a single binary with no runtime dependencies.
- Notes: Rust (USES=cargo).

### x11/hyprland-preview-share-picker

- Summary: `[NEW PORT] x11/hyprland-preview-share-picker: Hyprland screen share picker with window and monitor previews`
- Diff: `x11_hyprland-preview-share-picker.diff`
- WWW: https://github.com/WhySoBad/hyprland-preview-share-picker
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_09h49m51s`)
- Description: hyprland-preview-share-picker is an alternative screen share picker for xdg-desktop-portal-hyprland. It shows live previews of windows and monitors in a GTK4 layer-shell dialog, supports region selection through an external tool such as slurp, and is styled with SCSS and configured through a YAML file described by an installed JSON schema.
- Notes: Rust (USES=cargo), GTK4. Pairs with x11/xdg-desktop-portal-hyprland.

## Omarchy-family applications

### math/omacalc

- Summary: `[NEW PORT] math/omacalc: Dead-simple calculator built with Qt Quick`
- Diff: `math_omacalc.diff`
- WWW: https://github.com/omacom-io/omacalc
- License: MIT OFL11
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h04m06s`)
- Description: Omacalc is a dead-simple desktop calculator built with Qt Quick. It is part of the Omarchy desktop and follows the system light/dark theme via the XDG desktop portal. It ships its own embedded iA Writer Mono font.
- Notes: OFL11 covers the embedded font. The `.desktop` file comes from the port's files/ and has no MimeType, so portlint's desktop-file-utils hint does not apply.

### multimedia/omacut

- Summary: `[NEW PORT] multimedia/omacut: Dead-simple video length trimmer built with Qt Quick and FFmpeg`
- Diff: `multimedia_omacut.diff`
- WWW: https://github.com/omacom-io/omacut
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h08m10s`)
- Description: Omacut is a dead-simple video length trimmer built with Qt Quick. Open a video, drag the in and out points on the thumbnail strip, and export the trimmed clip. Probing, thumbnails and the actual cut are done by the ffmpeg and ffprobe command-line tools. It is part of the Omarchy desktop.

### editors/omawrite

- Summary: `[NEW PORT] editors/omawrite: Dead-simple Markdown writing app built with Qt Quick`
- Diff: `editors_omawrite.diff`
- WWW: https://github.com/omacom-io/omawrite
- License: MIT OFL11
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h13m54s`)
- Description: Omawrite is a dead-simple, distraction-free Markdown writing app built with Qt Quick. It offers live Markdown syntax highlighting, follows the system light/dark theme via the XDG desktop portal, and ships its own embedded iA Writer Mono font. It is part of the Omarchy desktop.

### editors/omarchy-nvim

- Summary: `[NEW PORT] editors/omarchy-nvim: LazyVim based Neovim configuration from Omarchy`
- Diff: `editors_omarchy-nvim.diff`
- WWW: https://github.com/omacom/omarchy-pkgs
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h18m17s`)
- Description: omarchy-nvim is the Neovim configuration shipped with Omarchy: the LazyVim starter configuration plus Omarchy customizations (live theme reloading, transparency, a remote-session clipboard provider and a few defaults). The configuration is installed read-only under share/omarchy-nvim/config for users or tooling to copy into ~/.config/nvim. On first start lazy.nvim downloads the plugins with git.
- Notes: Data-only port (no build). Reviewers may ask whether a configuration bundle belongs in the tree; it is what x11-wm/omarchy installs for new users.

### graphics/omasnap

- Summary: `[NEW PORT] graphics/omasnap: Native Wayland screenshot and annotation overlay for Hyprland`
- Diff: `graphics_omasnap.diff`
- WWW: https://github.com/omacom/omasnap
- License: ISCL MIT OFL11
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h25m06s`)
- Description: Omasnap is a native Wayland screenshot and annotation overlay built for Hyprland and the Omarchy desktop. It captures the screen through the ext-image-copy-capture protocol, then lets you crop, draw, highlight, blur, add text, OCR a region with Tesseract, pin snapshots on screen and copy or save the result.
- Notes: C++23, Qt 6 and KDE Frameworks 6. omasnap.desktop has no MimeType, so portlint's desktop-file-utils hint does not apply.

### graphics/tensaku

- Summary: `[NEW PORT] graphics/tensaku: Screenshot annotation tool for Wayland`
- Diff: `graphics_tensaku.diff`
- WWW: https://github.com/jondkinney/tensaku
- License: MPL20
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h34m49s`)
- Description: Tensaku is a screenshot annotation tool for Wayland compositors. It opens a captured image in a GTK4 layer-shell editor with arrows, boxes, text, highlights, blur, and numbered markers, and copies or saves the result. Omarchy uses it as the editor behind its screenshot shortcuts.
- Notes: Rust (USES=cargo), GTK4. Not Omarchy-specific despite the description; usable on any wlroots compositor.

### x11/owe

- Summary: `[NEW PORT] x11/owe: High-performance wallpaper engine for Omarchy (video, GIF, stills)`
- Diff: `x11_owe.diff`
- WWW: https://github.com/omacom/owe
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h52m32s`)
- Description: owe is the wallpaper engine of the Omarchy desktop. A small daemon (owed) follows the Omarchy background symlink and Hyprland state, and drives a renderer (owe-render) that draws MP4 or GIF video through libmpv, or still images, on wlr-layer-shell background surfaces. It pauses playback for fullscreen windows, blocklisted processes, battery power and idle, and exports a frame feed for the lock screen. The owe command-line client controls the daemon; owe-idle is a helper for hypridle and 10-owe-sync is an Omarchy theme-set hook.
- Notes: Meson. Submit together with x11/owe-lockfeed (same upstream, same version).

### x11/owe-lockfeed

- Summary: `[NEW PORT] x11/owe-lockfeed: Lock screen video feed QML module for the owe wallpaper engine`
- Diff: `x11_owe-lockfeed.diff`
- WWW: https://github.com/omacom/owe
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_10h57m46s`)
- Description: Owe.LockFeed is a QML module that shows the live video frame of the owe wallpaper engine on a Qt Quick lock screen. It connects to the owe-render feed socket and maps the shared-memory frames it receives into a scene graph texture, so the lock screen shows the same moving wallpaper as the desktop without decoding the video a second time.
- Notes: portlint suggests USE_LDCONFIG for the installed `libowe_lockfeed.so`; it is a QML plugin loaded with dlopen(3) from the QML import path, not a linked library, so USE_LDCONFIG is not needed.

### x11-themes/aether

- Summary: `[NEW PORT] x11-themes/aether: Desktop theming application that extracts colors from wallpapers`
- Diff: `x11-themes_aether.diff`
- WWW: https://github.com/omacom/aether
- License: MIT
- Testport: pass (`/usr/local/poudriere/data/logs/bulk/16amd64-omarchy/2026-10-01_11h01m56s`)
- Description: Aether is a visual theming application for the Omarchy desktop, usable standalone on other desktops as well. It extracts a 16-color palette from a wallpaper using a median-cut algorithm, offers several extraction modes and fine-tuning sliders, includes a wallpaper browser and editor, and applies cohesive themes to Hyprland, Waybar, terminals, editors and other applications through a template system. It also offers a command line interface and IPC commands for scripting.
- Notes: Go plus a web frontend built with npm. The frontend's npm dependencies are vendored as a second distfile so the build needs no network; that distfile is hosted as a GitHub release asset on jordanhubbard/freebsd-ports (tag `aether-4.30.0-npm-cache`). Reviewers usually want such vendor tarballs on a committer's distfile space (e.g. `https://people.freebsd.org/~<committer>/`) or `LOCAL/<committer>`; expect the committer to re-host it, or ask in the PR.
