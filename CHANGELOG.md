# Changelog

All notable changes to Dictado are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/).

## 0.4.1 — 2026-12-03

The organization is now **Ubuntu Tools** and its address changed.

### Changed

- **New addresses**: the website is <https://ubuntutools.github.io/dictado/> and the code is at
  <https://github.com/UbuntuTools/dictado>. Updates, the installers (Linux and Windows) and every
  link use them.

## 0.4.0 — 2026-12-03

Dictado now lives in the [UbuntuTools](https://github.com/UbuntuTools) organization.

### Added

- **Install without a terminal on Ubuntu**: download the `.deb`, double-click it and choose
  *Install* in the App Center. The website and every release offer it next to the one-line
  command.
- **Dictado for Windows** 10 and 11: a setup program, an icon next to the clock, and the same
  dictation (hold <kbd>Ctrl</kbd>+<kbd>Win</kbd>+<kbd>J</kbd>, or tap it for hands-free) and
  file transcription as on Linux. Everything still runs on your computer.
- **Software Update**: Dictado checks for new versions once a day and notifies you; update with
  one click from Dictado Settings. The download's SHA-256 fingerprint is verified first. Turn the
  daily check off with *Check Automatically* or `check_updates = false`.

### Changed

- **Dictado Settings has Macify's look**: glass cards over your blurred wallpaper, with
  *Transcribe Files…* and *Open Dictations* buttons at the top.
- New website address: <https://ubuntutools.github.io/dictado/>.
- The code was reorganized in layers (pure core, adapters, use cases, desktop), fully typed and
  covered by tests. Behaviour is the same as 0.3.0.

### Fixed

- A setting with the wrong type in `config.toml` is ignored with a warning instead of stopping
  the service.
- The service only answers the methods its D-Bus interface declares.

## 0.3.0 — 2026-12-02

- **Dictation is transcribed while you speak.** Each finished stretch of speech (cut at a pause, so no word is split) is turned into text in the background while you keep talking, so when you stop only the last few seconds are left. Measured on a Ryzen 5 7520U: 90 s of mixed Spanish and English is ready **5.6 s** after you stop, instead of 30.6 s; long dictations that took almost as long as you spoke are now ready in a few seconds.
- **No more Spanish turned into English.** The language only switches when the detector is sure. Before, a short or unclear Spanish phrase could be taken for English and come out translated ("So these are the documents."). Very short phrases are joined to their neighbours before detecting, which is also faster.
- Whisper uses every logical core (up to 8) by default: 10–15 % faster on a 4-core/8-thread laptop. `cpu_threads` still overrides it.

## 0.2.2 — 2026-11-18

- **Dictado has its own app.** Settings… in the top bar menu (and *Dictado* in the app grid) opens Dictado Settings with Dictado's own icon and name in the dock, instead of GNOME's Extensions app. Besides shortcuts and typing, it sets the dictation model, the languages and whether dictations are kept, and has shortcuts to the saved text folders.
- Fixed the shortcut format hint, which did not show in the settings.

## 0.2.1 — 2026-11-18

- Notifications for saved transcripts and transcribed files now preview the first lines of text. Click one (in the banner or in the notification list) to open the file, or use **Show in Folder**. They appear under Dictado's own name and icon.

## 0.2.0 — 2026-11-18

- **Spanish and English in the same recording**: the language is now detected phrase by phrase, so switching languages mid-sentence no longer drops or translates the other one. Applies to dictation, live transcripts and files.
- Live transcripts use the more accurate model for your own voice (the system audio keeps the faster one).
- **Everything in English**: top bar menu with short labels and shortcut hints (Dictate, Live Transcript, Transcribe File…), settings, notifications, transcript files (`Me` / `Others`) and folders (`~/Documents/Dictations`, `~/Documents/Transcripts`). An untouched 0.1.0 config and the old Spanish folders are migrated automatically.

## 0.1.0 — 2026-11-18

First release.

- **Dictation**: hold **Super+J**, speak and let go; the text is typed at your cursor in any app. A quick tap starts hands-free mode.
- **Live transcript** (**Super+Shift+J**): your microphone and the system audio go into a `.txt` ordered by time and saved as it goes, with an echo filter for speakers and a REC indicator.
- **Files**: `dictado transcribe video.mp4` writes `video.txt` with timestamps.
- Local Whisper via faster-whisper (CPU, int8); Spanish and English detected automatically.
- D-Bus API `dev.dictado.Dictado` for other extensions.
- Install without sudo: `curl -fsSL https://ubuntutools.github.io/dictado/install.sh | bash`
