# Builds dist\DictadoSetup.exe on Windows. Used by CI; also works locally:
#   powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$root = Resolve-Path "..\.."
python -m pip install --upgrade pip
python -m pip install "$root[windows]" "pyinstaller>=6.11"

$version = python -c "import dictado; print(dictado.__version__)"
$numeric = ($version -split "\.dev|rc|-")[0]
Write-Host "Building Dictado $version"

# Icon and Windows version resource
python -c "from PIL import Image; Image.open(r'$root\src\dictado\windows\icon.png').save('dictado.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
$parts = ($numeric.Split(".") + @("0", "0", "0"))[0..3] -join ", "
@"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($parts), prodvers=($parts)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'Ubuntu Tools'),
    StringStruct('FileDescription', 'Dictado - private voice dictation'),
    StringStruct('FileVersion', '$version'),
    StringStruct('ProductName', 'Dictado'),
    StringStruct('ProductVersion', '$version'),
    StringStruct('LegalCopyright', 'MIT License')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)
"@ | Set-Content -Encoding utf8 version.txt

python -m PyInstaller --noconfirm --clean --distpath "$root\dist" --workpath "$root\build" dictado.spec

# The packaged app must decode audio, detect speech and run Whisper.
$test = Start-Process "$root\dist\Dictado\Dictado.exe" -ArgumentList "--self-test" -Wait -PassThru
Get-Content "$env:APPDATA\Dictado\dictado.log" -ErrorAction SilentlyContinue | Select-Object -Last 20
if ($test.ExitCode -ne 0) { throw "Self-test failed with exit code $($test.ExitCode)" }

$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) { choco install innosetup --no-progress -y; }
& $iscc "/DAppVersion=$version" "/DNumericVersion=$numeric" dictado.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

$hash = (Get-FileHash "$root\dist\DictadoSetup.exe" -Algorithm SHA256).Hash.ToLower()
"$hash  DictadoSetup.exe" | Set-Content -Encoding ascii "$root\dist\DictadoSetup.exe.sha256"
Write-Host "Built dist\DictadoSetup.exe ($hash)"
