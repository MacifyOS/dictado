# Configuration and command line

## Where text is saved

| What | Where |
| --- | --- |
| Dictations | `~/Documents/Dictations/YYYY-MM-DD.txt` — one line per dictation, with its time |
| Live transcripts | `~/Documents/Transcripts/YYYY-MM-DD HH-MM.txt` — written line by line as you go |
| Files | Next to the file: `video.mp4` → `video.txt` |

## Settings

Most settings are in **Dictado Settings** (*Dictado* in the app grid). All of them live in
`~/.config/dictado/config.toml`, created with comments the first time. After editing it, run
`systemctl --user restart dictado`.

| Key | Default | Meaning |
| --- | --- | --- |
| `dictation_model` | `small` | Dictation, files and your own voice in live transcripts |
| `transcription_model` | `base` | System audio in live transcripts (must keep up in real time) |
| `detect_model` | `tiny` | Only detects the language |
| `languages` | `["es", "en"]` | Languages to recognize; with one, nothing is detected |
| `cpu_threads` | `0` | Whisper threads (0 = every logical core, up to 8) |
| `save_dictations` | `true` | Keep every dictation with its time |
| `dictation_dir`, `transcripts_dir` | `~/Documents/…` | Where text is saved |
| `mic_source` | `""` | PipeWire microphone (empty = default) |
| `mic_label`, `system_label` | `Me`, `Others` | Labels in live transcripts |
| `echo_filter` | `true` | Drop speaker echo from the microphone |
| `check_updates` | `true` | Look for new versions once a day and notify |

## Command line

```bash
dictado toggle                       # start or stop a dictation
dictado live                         # start or stop a live transcript
dictado transcribe a.m4a b.mp4       # transcribe files
dictado status                       # what the service is doing
dictado watch                        # print the service's D-Bus signals
dictado download                     # download the configured models
dictado bench audio.wav base small   # measure model speed on your computer
dictado settings                     # open Dictado Settings
```

## Updates

Dictado looks for a new version once a day and shows a notification when there is one. Open
**Dictado Settings → Software Update** and choose **Update Now**. Updates are never installed
without you.

## Uninstall

Installed from the **.deb**: remove *Dictado* in the App Center, or `sudo apt remove dictado`.

Installed with the **one-line command**:

```bash
~/.local/share/dictado/src/uninstall.sh
```

Your texts, settings and downloaded models are kept.
