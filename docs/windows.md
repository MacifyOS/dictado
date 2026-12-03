# Dictado on Windows

Windows 10 or 11, 64-bit. Everything runs on your computer, as on Linux.

## Install

1. Download [**DictadoSetup.exe**](https://github.com/UbuntuTools/dictado/releases/latest/download/DictadoSetup.exe).
   Its SHA-256 fingerprint is published next to it on the
   [release page](https://github.com/UbuntuTools/dictado/releases/latest).
2. Run it. It installs for your user only; no administrator rights are needed.
3. Windows may show *Windows protected your PC*, because the installer is not signed with a paid
   certificate yet. Choose **More info → Run anyway**.

The first time Dictado starts, it downloads the speech models (about 350 MB).

## Use

| Action | How |
| --- | --- |
| Dictate | Hold <kbd>Ctrl</kbd>+<kbd>Win</kbd>+<kbd>J</kbd>, speak, let go |
| Hands-free | Tap <kbd>Ctrl</kbd>+<kbd>Win</kbd>+<kbd>J</kbd>, speak, tap again |
| Transcribe a file | Dictado icon next to the clock → *Transcribe File…* |
| Everything else | Right-click the Dictado icon |

The icon turns red while Dictado is listening. The text is typed where your cursor is.

## Settings

*Settings* in the icon's menu opens `%APPDATA%\Dictado\config.toml`. The keys are the same as on
Linux ([list](configuration.md#settings)), plus `windows_shortcut`, for example
`windows_shortcut = "ctrl+alt+d"`. Restart Dictado (*Quit Dictado*, then open it again) after
changing it.

Dictations are saved to `Documents\Dictations`. The log is `%APPDATA%\Dictado\dictado.log`.

## Updates

Once a day Dictado checks for a new version. When there is one, it tells you and opens the
download page; run the new installer over the old one.

## Remove

**Settings → Apps → Installed apps → Dictado → Uninstall.** Your dictations and settings are
kept.

## Differences from Linux

| | Linux | Windows |
| --- | --- | --- |
| Dictation, files, two languages | ✓ | ✓ |
| Live transcript (you + your computer's audio) | ✓ | Not yet |
| Settings window | Dictado Settings | `config.toml` |
| Shortcut | <kbd>Super</kbd>+<kbd>J</kbd> | <kbd>Ctrl</kbd>+<kbd>Win</kbd>+<kbd>J</kbd> |
