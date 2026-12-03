# PyInstaller spec for Dictado on Windows: a windowed app folder (onedir).
# Built by packaging/windows/build.ps1.
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for package in (
    "dictado",
    "faster_whisper",  # bundles the Silero VAD model
    "ctranslate2",
    "onnxruntime",
    "av",
    "tokenizers",
    "huggingface_hub",
    "sounddevice",
    "_sounddevice_data",
    "pynput",
    "pystray",
):
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["launcher.py"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["gi", "pytest", "mypy", "ruff"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Dictado",
    icon="dictado.ico",
    console=False,
    version="version.txt",
)
coll = COLLECT(exe, a.binaries, a.datas, name="Dictado")
