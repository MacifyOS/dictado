# D-Bus API

Other extensions and scripts can drive Dictado over the session bus. Macify's menu bar uses it
to show dictation in its Live Activities.

| | |
| --- | --- |
| Bus | session |
| Name | `dev.dictado.Dictado` |
| Object | `/dev/dictado/Dictado` |
| Interface | `dev.dictado.Dictado1` ([definition](../src/dictado/desktop/dev.dictado.Dictado1.xml)) |

Calling any method starts the service if it is not running.

## Methods

| Method | Description |
| --- | --- |
| `StartDictation()`, `StopDictation()`, `CancelDictation()`, `Toggle()` | Dictation |
| `StartTranscription() → s path`, `StopTranscription() → s path`, `ToggleTranscription()` | Live transcript |
| `TranscribeFile(s path) → s output` | Runs in the background; `FileDone` when finished |
| `GetStatus() → a{sv}` | Every property |
| `Quit()` | Stops the service |

## Signals

| Signal | Description |
| --- | --- |
| `StateChanged(s dictation, s transcription)` | `idle` / `recording` / `processing`, and `idle` / `recording` |
| `DictationText(s text, s language)` | Dictation result; the extension types it |
| `Level(d level)` | Microphone level 0..1, about 10 times a second while dictating |
| `TranscriptLine(s speaker, s text, x unix_ms)` | Each new live transcript line |
| `FileProgress(s path, d fraction)` | File transcription progress |
| `FileDone(s path, s output)` | File transcription finished |
| `Error(s message)` | Something failed |

## Properties

Read-only, announced with `org.freedesktop.DBus.Properties.PropertiesChanged`:
`Dictation`, `Transcription`, `TranscriptPath`, `TranscriptionStarted` (unix ms), `ModelReady`.

## Example

```bash
gdbus call --session -d dev.dictado.Dictado -o /dev/dictado/Dictado \
  -m dev.dictado.Dictado1.Toggle
```

If another extension calls `Toggle`, Dictado's own extension still types the text (it listens
for `DictationText`), so the other one only needs to provide the button.

## Compatibility

The interface is versioned in its name. Methods, signals and properties of `Dictado1` are never
removed or changed; new ones may be added. A breaking change would become `Dictado2`.
