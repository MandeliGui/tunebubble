# Build dist\Tunebubble-Setup.exe. Run from the repository root on Windows.
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
python -m pip install -r requirements-qt.txt pyinstaller
$env:TUNEBUBBLE_VERSION = (python -c "import tunebubble; print(tunebubble.__version__)")

pyinstaller --noconfirm --clean --windowed --name Tunebubble `
  --icon packaging\windows\tunebubble.ico `
  --add-data "data\icons;data\icons" `
  --collect-all winrt --collect-all soundcard `
  --exclude-module gi --exclude-module tunebubble.mpris --exclude-module tunebubble.x11 `
  --paths . packaging\qt_entry.py

$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) { choco install innosetup -y --no-progress | Out-Null }
& $iscc packaging\windows\tunebubble.iss
