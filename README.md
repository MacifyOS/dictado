<p align="center">
  <img src="docs/images/banner.png" alt="Dictado — Speak. It types.">
</p>

<p align="center">
  <a href="https://ubuntutools.github.io/dictado/"><b>Website</b></a> ·
  <a href="https://github.com/UbuntuTools/dictado/releases/latest"><b>Download</b></a> ·
  <a href="docs/configuration.md">Guide</a> ·
  <a href="docs/architecture.md">How it works</a>
  <br><br>
  <a href="https://github.com/UbuntuTools/dictado/actions/workflows/ci.yml"><img src="https://github.com/UbuntuTools/dictado/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/UbuntuTools/dictado/releases/latest"><img src="https://img.shields.io/github/v/release/UbuntuTools/dictado?color=9b5cff" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-4f86ff" alt="MIT license"></a>
</p>

Dictado turns your voice into text on Linux and Windows. Whisper runs **on your own computer**: no account,
no cloud, nothing leaves it. Part of [Ubuntu Tools](https://github.com/UbuntuTools).

## Dictate anywhere

<img src="docs/images/how-it-works.png" alt="Hold Super+J, speak, let go: the text appears at your cursor">

Tap the shortcut instead of holding it for hands-free dictation. Switch between Spanish and
English mid-sentence; Dictado follows you.

## Transcribe meetings and classes

<img src="docs/images/live-transcript.png" alt="Live transcript of your voice and the system audio">

Got a recording? `dictado transcribe class.mp4` writes `class.txt` with timestamps.

## Install

**Linux** (Ubuntu with GNOME 48–50): download the
[**.deb** from the latest release](https://github.com/UbuntuTools/dictado/releases/latest), double-click
it and choose **Install** in the App Center. Or with one command:

```bash
curl -fsSL https://ubuntutools.github.io/dictado/install.sh | bash
```

Then **log out and back in**.

**Windows** 10 or 11: download
[**DictadoSetup.exe**](https://github.com/UbuntuTools/dictado/releases/latest/download/DictadoSetup.exe),
run it, and hold <kbd>Ctrl</kbd>+<kbd>Win</kbd>+<kbd>J</kbd> to dictate. See the
[Windows guide](docs/windows.md).

## Make it yours

<p align="center">
  <img src="docs/images/settings.png" width="460" alt="Dictado Settings">
</p>

Shortcuts, speech model, languages and folders — in **Dictado Settings**, or in
[`config.toml`](docs/configuration.md#settings).

## Learn more

| | |
| --- | --- |
| 📖 [Guide](docs/configuration.md) | Settings, saved files, command line, uninstall |
| 🪟 [Windows](docs/windows.md) | Install, use and remove Dictado on Windows |
| ⚙️ [How it works](docs/architecture.md) | Architecture, Wayland typing, languages, echo, speed |
| 🔌 [D-Bus API](docs/dbus-api.md) | Drive Dictado from other extensions and scripts |
| 🛠️ [Development](docs/development.md) | Set up, test and release |
| 📝 [Changelog](CHANGELOG.md) | What changed in each version |

## Privacy

Audio is processed on your computer and never saved; only the text is. The speech models are the
only download, once. Live transcripts record other people: **tell them and ask for consent**.

<sub>[MIT](LICENSE) © Jose David Carranza Angarita · [Contributing](https://github.com/UbuntuTools/.github/blob/main/CONTRIBUTING.md) · [Security](https://github.com/UbuntuTools/.github/blob/main/SECURITY.md)</sub>
