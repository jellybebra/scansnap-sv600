param(
    [string]$DriverDirectory = (Join-Path $PSScriptRoot 'reverse-engineering\home-4.0.0-sv600-driver'),
    [string]$LogPath = (Join-Path $PSScriptRoot 'install-sv600-windows-driver.log')
)

$ErrorActionPreference = 'Stop'
$driverInf = Join-Path $DriverDirectory 'SV600-x64.inf'

$isAdministrator = [Security.Principal.WindowsPrincipal]::new(
    [Security.Principal.WindowsIdentity]::GetCurrent()
).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdministrator) {
    throw 'Run this script from an elevated PowerShell process.'
}

if (-not (Test-Path -LiteralPath $driverInf)) {
    throw "The original PFU driver package was not found: $driverInf"
}

Start-Transcript -LiteralPath $logPath -Force
try {
    Write-Host 'Installing the original signed PFU ScanSnap SV600 driver...'
    & pnputil.exe /add-driver $driverInf /install
    if ($LASTEXITCODE -ne 0) {
        throw "pnputil /add-driver failed with exit code $LASTEXITCODE"
    }

    & pnputil.exe /scan-devices
    if ($LASTEXITCODE -ne 0) {
        throw "pnputil /scan-devices failed with exit code $LASTEXITCODE"
    }

    $scanner = Get-PnpDevice -PresentOnly | Where-Object {
        $_.InstanceId -like 'USB\VID_04C5&PID_128E*'
    } | Select-Object -First 1

    if (-not $scanner) {
        throw 'ScanSnap SV600 (USB VID_04C5 PID_128E) is not present.'
    }

    $scanner | Format-List Status, Class, FriendlyName
    $problemCode = (Get-PnpDeviceProperty -InstanceId $scanner.InstanceId `
        -KeyName 'DEVPKEY_Device_ProblemCode').Data
    Write-Host "PnP problem code: $problemCode"

    if ($scanner.Status -ne 'OK' -or $problemCode -ne 0) {
        throw "The driver package was added, but the scanner is not ready (status=$($scanner.Status), problem=$problemCode)."
    }
}
finally {
    Stop-Transcript
}
