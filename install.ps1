<#
.SYNOPSIS
    Better-Skill universal Windows installer.
.DESCRIPTION
    Detects Antigravity surfaces (CLI, Desktop App, IDE, VS Code extension),
    installs all Global Core Skills (26), Plugins (5 packs / 17 skills), Rules (10), and AGENTS.md,
    and optionally installs & configures Windows Terminal + PowerShell 7 + Oh My Posh + persistent FiraCode Nerd Font.
#>
[CmdletBinding()]
param(
    [string]$TargetHome = $HOME,
    [string]$AppDataDir = $env:APPDATA,
    [string]$LocalAppDataDir = $env:LOCALAPPDATA,
    [string]$WtSettingsPath = "",
    [string]$Workspace = "",
    [string]$RepoZipUrl = "https://github.com/lehieira/Better-Skill/archive/refs/heads/main.zip",
    [switch]$SkillsOnly,
    [switch]$TerminalOnly,
    [switch]$SkipPackageInstall,
    [switch]$SkipCommandProbe,
    [switch]$SkipVerify,
    [switch]$DryRun,
    [switch]$LoadFunctionsOnly
)

$ErrorActionPreference = "Stop"
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch {
}

function Write-Step {
    param([string]$Message)
    Write-Host "[Better-Skill] $Message" -ForegroundColor Cyan
}

function Write-Ok {
    param([string]$Message)
    Write-Host "  [OK] $Message" -ForegroundColor Green
}

function Write-WarnLine {
    param([string]$Message)
    Write-Host "  [WARN] $Message" -ForegroundColor Yellow
}

function Join-MultiPath {
    param([string[]]$Parts)
    $clean = @()
    foreach ($p in $Parts) {
        if (-not [string]::IsNullOrEmpty($p)) { $clean += $p }
    }
    return [System.IO.Path]::Combine([string[]]$clean)
}

function Ensure-Dir {
    param([string]$Path)
    if ($DryRun) { return }
    if (-not (Test-Path $Path)) {
        New-Item -ItemType Directory -Force -Path $Path | Out-Null
    }
}

function Ensure-RegistryKey {
    param([string]$RegPath)
    if ($DryRun) { return }
    if (-not (Test-Path $RegPath)) {
        New-Item -Path $RegPath -Force | Out-Null
    }
}

function Unblock-TreeFiles {
    param([string]$RootDir)
    if (-not (Test-Path $RootDir)) { return }
    Get-ChildItem -LiteralPath $RootDir -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
        try {
            Unblock-File -LiteralPath $_.FullName -ErrorAction Stop
        } catch {
            try {
                Remove-Item -LiteralPath ($_.FullName + ":Zone.Identifier") -Force -ErrorAction SilentlyContinue
            } catch {
            }
        }
    }
}

function Expand-ZipArchiveNative {
    <#
    .SYNOPSIS
        Extracts a .zip archive using .NET System.IO.Compression without relying on Microsoft.PowerShell.Archive (.psm1),
        which fails to autoload under ExecutionPolicy = Restricted on Windows PowerShell 5.1.
    #>
    param(
        [Parameter(Mandatory = $true)][string]$ZipPath,
        [Parameter(Mandatory = $true)][string]$DestinationDir
    )
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    Ensure-Dir $DestinationDir
    $destFull = [System.IO.Path]::GetFullPath($DestinationDir)
    if (-not $destFull.EndsWith([System.IO.Path]::DirectorySeparatorChar.ToString())) {
        $destFull += [System.IO.Path]::DirectorySeparatorChar
    }

    $archive = [System.IO.Compression.ZipFile]::OpenRead($ZipPath)
    try {
        foreach ($entry in $archive.Entries) {
            if ([string]::IsNullOrEmpty($entry.FullName)) { continue }
            $targetPath = [System.IO.Path]::GetFullPath((Join-Path $DestinationDir $entry.FullName))
            # Zip-Slip path traversal guard
            if (-not $targetPath.StartsWith($destFull, [System.StringComparison]::OrdinalIgnoreCase)) {
                throw "Blocked unsafe archive entry path: $($entry.FullName)"
            }
            if ($entry.FullName.EndsWith("/") -or $entry.FullName.EndsWith("\")) {
                if (-not (Test-Path $targetPath)) {
                    New-Item -ItemType Directory -Force -Path $targetPath | Out-Null
                }
            } else {
                $parent = [System.IO.Path]::GetDirectoryName($targetPath)
                if ($parent -and -not (Test-Path $parent)) {
                    New-Item -ItemType Directory -Force -Path $parent | Out-Null
                }
                [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $targetPath, $true)
            }
        }
    } finally {
        $archive.Dispose()
    }
}

function Invoke-ScriptInMemory {
    <#
    .SYNOPSIS
        Executes a local .ps1 file in-memory via ScriptBlock so it works even under ExecutionPolicy = Restricted
        and returns rich PowerShell objects directly. Use only for scripts that do not call `exit`.
    #>
    param(
        [Parameter(Mandatory = $true)][string]$ScriptPath,
        [hashtable]$Arguments = @{}
    )
    $code = [System.IO.File]::ReadAllText($ScriptPath, [System.Text.Encoding]::UTF8)
    $sb = [scriptblock]::Create($code)
    return (& $sb @Arguments)
}

function Invoke-ExternalScriptBypassPolicy {
    <#
    .SYNOPSIS
        Executes a local .ps1 script that calls `exit 0/1` inside an isolated child PowerShell process using
        in-memory ScriptBlock compilation via -EncodedCommand + env vars (immune to Restricted / GPO ExecutionPolicy).
    #>
    param(
        [Parameter(Mandatory = $true)][string]$ScriptPath,
        [hashtable]$Arguments = @{}
    )
    $shellExe = if ($PSVersionTable.PSEdition -eq "Core") {
        (Get-Process -Id $PID).Path
    } else {
        Join-MultiPath @($env:SystemRoot, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    }

    $prevScript = $env:BS_EXEC_SCRIPT
    $prevArgsJson = $env:BS_EXEC_ARGS_JSON
    try {
        $env:BS_EXEC_SCRIPT = $ScriptPath
        $env:BS_EXEC_ARGS_JSON = ($Arguments | ConvertTo-Json -Compress -Depth 4)
        $runner = @'
$ErrorActionPreference = 'Stop'
$raw = [System.IO.File]::ReadAllText($env:BS_EXEC_SCRIPT, [System.Text.Encoding]::UTF8)
$sb = [scriptblock]::Create($raw)
$argObj = if ($env:BS_EXEC_ARGS_JSON) { $env:BS_EXEC_ARGS_JSON | ConvertFrom-Json } else { $null }
$argHash = @{}
if ($argObj) {
    foreach ($p in $argObj.PSObject.Properties) {
        $argHash[$p.Name] = $p.Value
    }
}
& $sb @argHash
'@
        $encoded = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($runner))
        $outLines = & $shellExe -NoProfile -NonInteractive -EncodedCommand $encoded 2>&1
        $code = $LASTEXITCODE
        return ([PSCustomObject]@{
            ExitCode = $code
            Output   = @($outLines | ForEach-Object { "$_" })
        })
    } finally {
        $env:BS_EXEC_SCRIPT = $prevScript
        $env:BS_EXEC_ARGS_JSON = $prevArgsJson
    }
}

function Ensure-CurrentUserExecutionPolicy {
    if ($DryRun) {
        Write-Step "[DryRun] Would ensure CurrentUser PowerShell ExecutionPolicy allows local profiles (RemoteSigned)"
        return
    }
    try {
        $cur = Get-ExecutionPolicy -Scope CurrentUser -ErrorAction Stop
        $eff = Get-ExecutionPolicy -ErrorAction Stop
        if ($eff -in @("Restricted", "Undefined") -or $cur -in @("Restricted", "Undefined")) {
            Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force -ErrorAction Stop
            Write-Ok "Configured PowerShell ExecutionPolicy (CurrentUser -> RemoteSigned) so Oh My Posh profile loads cleanly"
        } else {
            Write-Ok "PowerShell ExecutionPolicy already allows local profiles ($eff)"
        }
    } catch {
        # Fallback when Microsoft.PowerShell.Security cannot autoload (e.g. Restricted host session)
        try {
            $epReg = "HKCU:\Software\Microsoft\PowerShell\1\ShellIds\Microsoft.PowerShell"
            Ensure-RegistryKey $epReg
            $curVal = (Get-ItemProperty -Path $epReg -Name "ExecutionPolicy" -ErrorAction SilentlyContinue).ExecutionPolicy
            if ([string]::IsNullOrWhiteSpace($curVal) -or $curVal -eq "Restricted") {
                New-ItemProperty -Path $epReg -Name "ExecutionPolicy" -Value "RemoteSigned" -PropertyType String -Force | Out-Null
                Write-Ok "Configured Windows PowerShell CurrentUser ExecutionPolicy -> RemoteSigned via HKCU"
            }
        } catch {
            Write-WarnLine "Could not set CurrentUser ExecutionPolicy automatically (may be enforced by Group Policy): $($_.Exception.Message)"
        }
    }
}

function Backup-FileIfChanged {
    param(
        [string]$Path,
        [string]$NewContent = ""
    )
    if ($DryRun -or -not (Test-Path $Path)) { return }
    if ($NewContent -ne "") {
        $oldContent = [System.IO.File]::ReadAllText($Path, [System.Text.Encoding]::UTF8)
        if ($oldContent -eq $NewContent) { return }
    }
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $bakPath = "$Path.bak.$stamp"
    Copy-Item -Force -Path $Path -Destination $bakPath
    Write-Ok "Backed up $(Split-Path -Leaf $Path) -> $(Split-Path -Leaf $bakPath)"
}

function Write-Utf8NoBom {
    param(
        [string]$Path,
        [string]$Content
    )
    if ($DryRun) {
        Write-Step "[DryRun] Would write $Path"
        return
    }
    Ensure-Dir (Split-Path -Parent $Path)
    [System.IO.File]::WriteAllText($Path, $Content, [System.Text.UTF8Encoding]::new($false))
}

function Copy-FileSafe {
    param(
        [string]$Source,
        [string]$Destination,
        [switch]$BackupExisting
    )
    if ($DryRun) {
        Write-Step "[DryRun] Would copy $Source -> $Destination"
        return
    }
    Ensure-Dir (Split-Path -Parent $Destination)
    if ($BackupExisting -and (Test-Path $Destination)) {
        $srcBytes = [System.IO.File]::ReadAllBytes($Source)
        $dstBytes = [System.IO.File]::ReadAllBytes($Destination)
        $same = ($srcBytes.Length -eq $dstBytes.Length)
        if ($same) {
            for ($i = 0; $i -lt $srcBytes.Length; $i++) {
                if ($srcBytes[$i] -ne $dstBytes[$i]) { $same = $false; break }
            }
        }
        if (-not $same) {
            Backup-FileIfChanged -Path $Destination
        }
    }
    Copy-Item -Force -Path $Source -Destination $Destination
}

function Copy-DirectoryTree {
    param(
        [string]$SourceDir,
        [string]$DestDir
    )
    if ($DryRun) {
        Write-Step "[DryRun] Would sync directory $SourceDir -> $DestDir"
        return
    }
    Ensure-Dir $DestDir
    Get-ChildItem -LiteralPath $SourceDir -Directory | ForEach-Object {
        Copy-DirectoryTree -SourceDir $_.FullName -DestDir (Join-Path $DestDir $_.Name)
    }
    Get-ChildItem -LiteralPath $SourceDir -File | ForEach-Object {
        Copy-Item -Force -Path $_.FullName -Destination (Join-Path $DestDir $_.Name)
    }
}

function Refresh-ProcessPath {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machinePath;$userPath"
}

function Test-ToolAvailable {
    param(
        [string]$CommandName,
        [string[]]$FallbackPaths = @()
    )
    if (Get-Command $CommandName -ErrorAction SilentlyContinue) { return $true }
    foreach ($fp in $FallbackPaths) {
        if ($fp -and (Test-Path $fp)) { return $true }
    }
    return $false
}

function Test-IsAdministrator {
    try {
        $principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
        return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch {
        return $false
    }
}

function Install-WingetPackageIfMissing {
    param(
        [string]$CommandName,
        [string]$WingetId,
        [string]$DisplayName,
        [string[]]$FallbackPaths = @(),
        [switch]$ForceWinget
    )
    if (-not $ForceWinget -and (Test-ToolAvailable -CommandName $CommandName -FallbackPaths $FallbackPaths)) {
        Write-Ok "$DisplayName already installed"
        return $true
    }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-WarnLine "winget not found; cannot auto-install $DisplayName ($WingetId)."
        return $false
    }
    Write-Step "Installing $DisplayName ($WingetId) via winget..."
    & winget install --id $WingetId -e --source winget --accept-source-agreements --accept-package-agreements --silent
    Refresh-ProcessPath
    if (Test-ToolAvailable -CommandName $CommandName -FallbackPaths $FallbackPaths) {
        Write-Ok "$DisplayName installed"
        return $true
    }
    Write-WarnLine "$DisplayName installation completed with warning or requires restarting terminal."
    return $false
}

function Get-InstalledMsixOrToolVersion {
    param(
        [string]$AppxName,
        [string]$CommandName = ""
    )
    try {
        $pkg = Get-AppxPackage -Name $AppxName -ErrorAction SilentlyContinue | Sort-Object { [version]$_.Version } -Descending | Select-Object -First 1
        if ($pkg -and $pkg.Version) {
            return ([version]$pkg.Version)
        }
    } catch {
    }
    if ($CommandName -eq "pwsh" -and -not $SkipCommandProbe) {
        $cmd = Get-Command pwsh -ErrorAction SilentlyContinue
        if ($cmd) {
            try {
                $verStr = (& pwsh -NoProfile -Command '$PSVersionTable.PSVersion.ToString()' 2>$null | Select-Object -First 1).Trim()
                if ($verStr -match '^(\d+\.\d+\.\d+)') {
                    return ([version]($Matches[1] + ".0"))
                }
            } catch {
            }
        }
    }
    return $null
}

function Install-MsixBundleIfNeeded {
    param(
        [string]$DisplayName,
        [string]$AppxName,
        [version]$MinVersion,
        [string]$BundleUrl,
        [string]$WingetId,
        [string]$CommandName,
        [string[]]$FallbackPaths = @()
    )
    $currentVer = Get-InstalledMsixOrToolVersion -AppxName $AppxName -CommandName $CommandName
    if ($currentVer -and ($currentVer -ge $MinVersion)) {
        Write-Ok "$DisplayName $currentVer already installed (>= $MinVersion)"
        return $true
    }

    if ($DryRun) {
        $currText = if ($currentVer) { "$currentVer" } else { "not installed" }
        Write-Step "[DryRun] Would install/upgrade $DisplayName ($currText -> $MinVersion) from $BundleUrl (winget fallback: $WingetId)"
        return $true
    }

    $tmpDir = Join-Path $env:TEMP ("BetterSkill-Pkg-" + [guid]::NewGuid().ToString("N"))
    try {
        Ensure-Dir $tmpDir
        $fileName = [System.IO.Path]::GetFileName(($BundleUrl -split '\?')[0])
        $bundlePath = Join-Path $tmpDir $fileName
        Write-Step "Downloading $DisplayName ($MinVersion) from $BundleUrl..."
        if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
            & curl.exe -fSL --retry 2 -o $bundlePath $BundleUrl
            if ($LASTEXITCODE -ne 0 -or -not (Test-Path $bundlePath)) {
                throw "curl.exe failed with exit code $LASTEXITCODE"
            }
        } else {
            Invoke-WebRequest -Uri $BundleUrl -OutFile $bundlePath -UseBasicParsing
        }

        Write-Step "Installing $DisplayName via Add-AppxPackage..."
        Add-AppxPackage -Path $bundlePath -ErrorAction Stop
        Refresh-ProcessPath
        Write-Ok "$DisplayName installed via MSIX bundle"
        return $true
    } catch {
        Write-WarnLine "Add-AppxPackage failed for $DisplayName ($($_.Exception.Message)). Trying winget fallback ($WingetId)..."
        return (Install-WingetPackageIfMissing -CommandName $CommandName -WingetId $WingetId -DisplayName $DisplayName -FallbackPaths $FallbackPaths -ForceWinget)
    } finally {
        if (Test-Path $tmpDir) {
            Remove-Item -Recurse -Force $tmpDir -ErrorAction SilentlyContinue
        }
    }
}

# ---------------- Persistent Windows Font Installation ----------------

function Get-TrueTypeFontFullName {
    <#
    .SYNOPSIS
        Parses the binary TrueType/OpenType 'name' table to extract Name ID 4 (Full Font Name),
        matching the exact Registry value name Windows Font Cache expects across reboots.
    #>
    param(
        [Parameter(Mandatory = $true)][string]$FontPath
    )
    $fallback = [System.IO.Path]::GetFileNameWithoutExtension($FontPath)
    if (-not (Test-Path -LiteralPath $FontPath)) { return $fallback }

    $fs = [System.IO.File]::OpenRead($FontPath)
    try {
        if ($fs.Length -lt 12) { return $fallback }
        $buf2 = New-Object byte[] 2
        $buf4 = New-Object byte[] 4
        function Read-U16([System.IO.Stream]$s, [byte[]]$b) {
            if ($s.Read($b, 0, 2) -ne 2) { throw "EOF" }
            return [uint16](([uint16]$b[0] -shl 8) -bor [uint16]$b[1])
        }
        function Read-U32([System.IO.Stream]$s, [byte[]]$b) {
            if ($s.Read($b, 0, 4) -ne 4) { throw "EOF" }
            return ([uint32]$b[0] -shl 24) -bor ([uint32]$b[1] -shl 16) -bor ([uint32]$b[2] -shl 8) -bor [uint32]$b[3]
        }

        [void](Read-U32 $fs $buf4) # sfntVersion
        $numTables = Read-U16 $fs $buf2
        [void]$fs.Seek(12, [System.IO.SeekOrigin]::Begin)

        $nameOffset = [uint32]0
        for ($i = 0; $i -lt $numTables; $i++) {
            if (($fs.Position + 16) -gt $fs.Length) { break }
            [void]$fs.Read($buf4, 0, 4)
            $tag = [System.Text.Encoding]::ASCII.GetString($buf4)
            [void](Read-U32 $fs $buf4) # checksum
            $tblOffset = Read-U32 $fs $buf4
            [void](Read-U32 $fs $buf4) # length
            if ($tag -eq "name") {
                $nameOffset = $tblOffset
                break
            }
        }
        if ($nameOffset -eq 0 -or ($nameOffset + 6) -gt $fs.Length) { return $fallback }

        [void]$fs.Seek($nameOffset, [System.IO.SeekOrigin]::Begin)
        [void](Read-U16 $fs $buf2) # format
        $count = Read-U16 $fs $buf2
        $stringOffset = Read-U16 $fs $buf2
        $storageBase = [int64]$nameOffset + [int64]$stringOffset

        $bestName = $null
        $bestPriority = 99
        for ($i = 0; $i -lt $count; $i++) {
            $recPos = [int64]$nameOffset + 6 + ([int64]$i * 12)
            if (($recPos + 12) -gt $fs.Length) { break }
            [void]$fs.Seek($recPos, [System.IO.SeekOrigin]::Begin)
            $platformId = Read-U16 $fs $buf2
            $encodingId = Read-U16 $fs $buf2
            $languageId = Read-U16 $fs $buf2
            $nameId     = Read-U16 $fs $buf2
            $strLen     = Read-U16 $fs $buf2
            $strOff     = Read-U16 $fs $buf2

            if ($nameId -ne 4 -or $strLen -eq 0) { continue }
            $priority = 99
            $encoding = $null
            if ($platformId -eq 3 -and $encodingId -eq 1 -and $languageId -eq 0x0409) {
                $priority = 1
                $encoding = [System.Text.Encoding]::BigEndianUnicode
            } elseif ($platformId -eq 3 -and ($encodingId -eq 1 -or $encodingId -eq 10)) {
                $priority = 2
                $encoding = [System.Text.Encoding]::BigEndianUnicode
            } elseif ($platformId -eq 1 -and $encodingId -eq 0) {
                $priority = 3
                $encoding = [System.Text.Encoding]::ASCII
            }

            if ($priority -lt $bestPriority -and $null -ne $encoding) {
                $strPos = $storageBase + [int64]$strOff
                if (($strPos + $strLen) -le $fs.Length) {
                    [void]$fs.Seek($strPos, [System.IO.SeekOrigin]::Begin)
                    $strBytes = New-Object byte[] $strLen
                    if ($fs.Read($strBytes, 0, $strLen) -eq $strLen) {
                        $decoded = ($encoding.GetString($strBytes)).Trim([char]0, ' ')
                        if (-not [string]::IsNullOrWhiteSpace($decoded)) {
                            $bestName = $decoded
                            $bestPriority = $priority
                            if ($bestPriority -eq 1) { break }
                        }
                    }
                }
            }
        }
        if (-not [string]::IsNullOrWhiteSpace($bestName)) { return $bestName }
        return $fallback
    } catch {
        return $fallback
    } finally {
        $fs.Dispose()
    }
}

function Ensure-NativeFontHelper {
    if (-not ([System.Management.Automation.PSTypeName]'BetterSkill.NativeFont').Type) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

namespace BetterSkill {
    public static class NativeFont {
        [DllImport("gdi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        public static extern int AddFontResourceW(string lpszFilename);

        [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        public static extern IntPtr SendMessageTimeoutW(
            IntPtr hWnd, uint Msg, UIntPtr wParam, IntPtr lParam,
            uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);

        public static void BroadcastFontChange() {
            UIntPtr result;
            SendMessageTimeoutW((IntPtr)0xffff, 0x001D, UIntPtr.Zero, IntPtr.Zero, 0x0002, 5000, out result);
        }
    }
}
'@
    }
}

function Test-FontDirAppContainerAcl {
    <#
    .SYNOPSIS
        Verifies language-independent SIDs S-1-15-2-1 (ALL APPLICATION PACKAGES) and S-1-5-19 (LOCAL SERVICE / FontCache)
        have Allow Read access on a per-user Fonts folder so Windows Terminal (MSIX) and FontCache keep fonts after reboot.
    #>
    param([string]$DirPath)
    if (-not (Test-Path -LiteralPath $DirPath)) { return $false }
    try {
        $acl = $null
        $di = New-Object System.IO.DirectoryInfo($DirPath)
        if ($PSVersionTable.PSEdition -eq "Core") {
            $acl = [System.IO.FileSystemAclExtensions]::GetAccessControl($di)
        } else {
            $acl = [System.IO.Directory]::GetAccessControl($DirPath)
        }
        $rules = $acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier])
        $hasAppPkg = $false
        $hasLocalSvc = $false
        $readMask = [int][System.Security.AccessControl.FileSystemRights]::ReadAndExecute
        foreach ($r in $rules) {
            if ($r.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { continue }
            $rights = [int]$r.FileSystemRights
            $hasRead = (($rights -band $readMask) -eq $readMask) -or (($rights -band 0x10000000) -ne 0) -or (($rights -band 0x80000000) -ne 0)
            if (-not $hasRead) { continue }
            if ($r.IdentityReference.Value -eq "S-1-15-2-1") { $hasAppPkg = $true }
            if ($r.IdentityReference.Value -eq "S-1-5-19") { $hasLocalSvc = $true }
        }
        return ($hasAppPkg -and $hasLocalSvc)
    } catch {
        return $false
    }
}

function Grant-UserFontReadAcl {
    param([string]$DirPath)
    if ($DryRun -or -not (Test-Path -LiteralPath $DirPath)) { return }
    try {
        # Grant ALL APPLICATION PACKAGES (Windows Terminal MSIX), ALL RESTRICTED APPLICATION PACKAGES, and LOCAL SERVICE (FontCache)
        & icacls.exe $DirPath /grant "*S-1-15-2-1:(OI)(CI)(RX)" /grant "*S-1-15-2-2:(OI)(CI)(RX)" /grant "*S-1-5-19:(OI)(CI)(RX)" /T /Q 2>$null | Out-Null
    } catch {
        Write-WarnLine "Could not apply AppContainer/FontCache ACLs on ${DirPath}: $($_.Exception.Message)"
    }
}

function Test-FiraCodeFontRegistered {
    param(
        [Parameter(Mandatory = $true)][string]$FontDir,
        [Parameter(Mandatory = $true)][string]$RegistryPath,
        [switch]$ExpectFullPath,
        [switch]$SkipAclCheck
    )
    $requiredFiles = @(
        "FiraCodeNerdFont-Regular.ttf",
        "FiraCodeNerdFontMono-Regular.ttf",
        "FiraCodeNerdFontMono-SemiBold.ttf"
    )
    if (-not (Test-Path -LiteralPath $FontDir) -or -not (Test-Path $RegistryPath)) {
        return $false
    }

    $regItem = Get-ItemProperty -Path $RegistryPath -ErrorAction SilentlyContinue
    if (-not $regItem) { return $false }

    $validEntries = @{}
    foreach ($prop in $regItem.PSObject.Properties) {
        if ($prop.Name -like "PS*") { continue }
        if ($prop.Name -match '^FiraCode Nerd Font.*\(TrueType\)$') {
            $val = [string]$prop.Value
            if (-not [string]::IsNullOrWhiteSpace($val)) {
                $validEntries[$val.ToLowerInvariant()] = $prop.Name
            }
        }
    }

    foreach ($req in $requiredFiles) {
        $fullPath = Join-Path $FontDir $req
        if (-not (Test-Path -LiteralPath $fullPath)) { return $false }
        if ((Get-Item -LiteralPath $fullPath).Length -le 0) { return $false }

        $expectedVal = if ($ExpectFullPath) { $fullPath.ToLowerInvariant() } else { $req.ToLowerInvariant() }
        if (-not $validEntries.ContainsKey($expectedVal)) {
            return $false
        }
    }

    if ($ExpectFullPath -and -not $SkipAclCheck) {
        if (-not (Test-FontDirAppContainerAcl -DirPath $FontDir)) {
            return $false
        }
    }

    return $true
}

function Register-FontFiles {
    param(
        [Parameter(Mandatory = $true)][System.IO.FileInfo[]]$SourceFiles,
        [Parameter(Mandatory = $true)][string]$FontDir,
        [Parameter(Mandatory = $true)][string]$RegistryPath,
        [switch]$StoreFullPath,
        [switch]$SkipWin32Broadcast,
        [switch]$SkipAclGrant
    )
    Ensure-Dir $FontDir
    Ensure-RegistryKey $RegistryPath

    # Remove stale broken filename-style entries (e.g. 'FiraCodeNerdFontMono-SemiBold (TrueType)') from old installs
    $existingProps = Get-ItemProperty -Path $RegistryPath -ErrorAction SilentlyContinue
    if ($existingProps) {
        foreach ($p in $existingProps.PSObject.Properties) {
            if ($p.Name -like "PS*") { continue }
            if ($p.Name -match '^FiraCodeNerdFont') {
                Remove-ItemProperty -Path $RegistryPath -Name $p.Name -ErrorAction SilentlyContinue
            }
        }
    }

    if (-not $SkipWin32Broadcast) {
        Ensure-NativeFontHelper
    }

    $registeredCount = 0
    foreach ($sf in $SourceFiles) {
        $dst = Join-Path $FontDir $sf.Name
        $needCopy = $true
        if (Test-Path -LiteralPath $dst) {
            $srcFull = [System.IO.Path]::GetFullPath($sf.FullName)
            $dstFull = [System.IO.Path]::GetFullPath($dst)
            if ($srcFull.Equals($dstFull, [System.StringComparison]::OrdinalIgnoreCase)) {
                $needCopy = $false
            } else {
                try {
                    if ((Get-Item -LiteralPath $dst).Length -eq $sf.Length) {
                        $needCopy = $false
                    }
                } catch {
                }
            }
        }

        if ($needCopy) {
            try {
                Copy-Item -Force -LiteralPath $sf.FullName -Destination $dst -ErrorAction Stop
            } catch {
                # Survive file-in-use locks if an identical/valid font file is already loaded by an open terminal
                if (-not ((Test-Path -LiteralPath $dst) -and ((Get-Item -LiteralPath $dst).Length -gt 0))) {
                    throw
                }
            }
        }

        try {
            Unblock-File -LiteralPath $dst -ErrorAction SilentlyContinue
        } catch {
            try { Remove-Item -LiteralPath ($dst + ":Zone.Identifier") -Force -ErrorAction SilentlyContinue } catch {}
        }

        $fullName = Get-TrueTypeFontFullName -FontPath $dst
        $regName = "$fullName (TrueType)"
        $regVal = if ($StoreFullPath) { $dst } else { $sf.Name }
        New-ItemProperty -Path $RegistryPath -Name $regName -Value $regVal -PropertyType String -Force | Out-Null

        if (-not $SkipWin32Broadcast) {
            try { [void][BetterSkill.NativeFont]::AddFontResourceW($dst) } catch {}
        }
        $registeredCount++
    }

    if ($StoreFullPath -and -not $SkipAclGrant) {
        Grant-UserFontReadAcl -DirPath $FontDir
    }

    if (-not $SkipWin32Broadcast -and $registeredCount -gt 0) {
        try { [BetterSkill.NativeFont]::BroadcastFontChange() } catch {}
    }

    return $registeredCount
}

function Install-FiraCodeNerdFont {
    $sysFontDir = Join-MultiPath @($env:SystemRoot, "Fonts")
    $sysRegPath = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"
    $userFontDir = Join-MultiPath @($LocalAppDataDir, "Microsoft", "Windows", "Fonts")
    $userRegPath = "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts"

    # 1. If already properly registered system-wide (HKLM), we are done regardless of elevation
    if (Test-FiraCodeFontRegistered -FontDir $sysFontDir -RegistryPath $sysRegPath) {
        Write-Ok "FiraCode Nerd Font already registered system-wide (HKLM)"
        return
    }

    $isAdmin = Test-IsAdministrator
    $targetDir = if ($isAdmin) { $sysFontDir } else { $userFontDir }
    $targetReg = if ($isAdmin) { $sysRegPath } else { $userRegPath }
    $storeFullPath = (-not $isAdmin)
    $scopeLabel = if ($isAdmin) { "System-wide (HKLM)" } else { "Per-User (HKCU + FontCache/AppContainer ACL)" }

    # 2. If running non-admin and HKCU + files + AppContainer/FontCache ACLs are already healthy, done
    if (-not $isAdmin -and (Test-FiraCodeFontRegistered -FontDir $userFontDir -RegistryPath $userRegPath -ExpectFullPath)) {
        Write-Ok "FiraCode Nerd Font already registered ($scopeLabel)"
        return
    }

    # 3. Self-healing fast path: if core .ttf files already exist in targetDir (e.g. broken oh-my-posh install), repair Registry & ACLs directly
    $existingCore = @(
        "FiraCodeNerdFont-Regular.ttf",
        "FiraCodeNerdFontMono-Regular.ttf",
        "FiraCodeNerdFontMono-SemiBold.ttf"
    ) | Where-Object { Test-Path -LiteralPath (Join-Path $targetDir $_) }

    if ($existingCore.Count -eq 3) {
        Write-Step "Repairing FiraCode Nerd Font registration & permissions ($scopeLabel)..."
        $localTtf = @(Get-ChildItem -LiteralPath $targetDir -Filter "FiraCodeNerdFont*.ttf" -File -ErrorAction SilentlyContinue)
        if ($localTtf.Count -gt 0) {
            $count = Register-FontFiles -SourceFiles $localTtf -FontDir $targetDir -RegistryPath $targetReg -StoreFullPath:$storeFullPath
            if ($isAdmin -and (Test-Path $userRegPath)) {
                $uProps = Get-ItemProperty -Path $userRegPath -ErrorAction SilentlyContinue
                if ($uProps) {
                    foreach ($p in $uProps.PSObject.Properties) {
                        if ($p.Name -notlike "PS*" -and $p.Name -match '^FiraCode') {
                            Remove-ItemProperty -Path $userRegPath -Name $p.Name -ErrorAction SilentlyContinue
                        }
                    }
                }
            }
            Write-Ok "Repaired $count FiraCode Nerd Font faces -> $scopeLabel"
            return
        }
    }

    # 4. Clean install from official Nerd Fonts release zip
    Write-Step "Downloading & installing persistent FiraCode Nerd Font ($scopeLabel)..."
    $fontTmp = Join-Path $env:TEMP ("FiraCode-" + [guid]::NewGuid().ToString("N"))
    try {
        Ensure-Dir $fontTmp
        $zipPath = Join-Path $fontTmp "FiraCode.zip"
        $fontUrl = "https://github.com/ryanoasis/nerd-fonts/releases/latest/download/FiraCode.zip"
        if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
            & curl.exe -fSL --retry 2 -o $zipPath $fontUrl
            if ($LASTEXITCODE -ne 0 -or -not (Test-Path $zipPath)) {
                throw "curl.exe failed with exit code $LASTEXITCODE"
            }
        } else {
            $prevPref = $ProgressPreference
            try {
                $ProgressPreference = "SilentlyContinue"
                Invoke-WebRequest -Uri $fontUrl -OutFile $zipPath -UseBasicParsing
            } finally {
                $ProgressPreference = $prevPref
            }
        }

        $extractDir = Join-Path $fontTmp "extracted"
        Expand-ZipArchiveNative -ZipPath $zipPath -DestinationDir $extractDir
        $ttfFiles = @(Get-ChildItem -LiteralPath $extractDir -Filter "*.ttf" -Recurse -File)
        if ($ttfFiles.Count -eq 0) {
            throw "No .ttf files found inside FiraCode.zip"
        }

        $count = Register-FontFiles -SourceFiles $ttfFiles -FontDir $targetDir -RegistryPath $targetReg -StoreFullPath:$storeFullPath
        if ($isAdmin -and (Test-Path $userRegPath)) {
            $uProps = Get-ItemProperty -Path $userRegPath -ErrorAction SilentlyContinue
            if ($uProps) {
                foreach ($p in $uProps.PSObject.Properties) {
                    if ($p.Name -notlike "PS*" -and $p.Name -match '^FiraCode') {
                        Remove-ItemProperty -Path $userRegPath -Name $p.Name -ErrorAction SilentlyContinue
                    }
                }
            }
        }

        if (Test-FiraCodeFontRegistered -FontDir $targetDir -RegistryPath $targetReg -ExpectFullPath:$storeFullPath) {
            Write-Ok "Installed & verified $count FiraCode Nerd Font faces -> $scopeLabel"
        } else {
            Write-WarnLine "Installed $count FiraCode Nerd Font faces into $targetDir, but post-install verification reported incomplete ACL or Registry state."
        }
    } catch {
        Write-WarnLine "Could not auto-install FiraCode Nerd Font: $($_.Exception.Message)"
    } finally {
        if (Test-Path $fontTmp) { Remove-Item -Recurse -Force $fontTmp -ErrorAction SilentlyContinue }
    }
}

function Merge-ProfileFile {
    param(
        [string]$ProfilePath,
        [string]$TemplatePath
    )
    $block = ([System.IO.File]::ReadAllText($TemplatePath, [System.Text.Encoding]::UTF8)).TrimEnd()
    $startMarker = "# >>> Better-Skill Oh My Posh >>>"
    $endMarker = "# <<< Better-Skill Oh My Posh <<<"

    if (-not (Test-Path $ProfilePath)) {
        Write-Utf8NoBom -Path $ProfilePath -Content ($block + "`r`n")
        Write-Ok "Created PowerShell profile: $ProfilePath"
        return
    }

    $current = [System.IO.File]::ReadAllText($ProfilePath, [System.Text.Encoding]::UTF8)
    $pattern = "(?ms)" + [regex]::Escape($startMarker) + ".*?" + [regex]::Escape($endMarker)
    if ($current -match $pattern) {
        $updated = [regex]::Replace($current, $pattern, $block)
    } else {
        $updated = $current.TrimEnd() + "`r`n`r`n" + $block + "`r`n"
    }

    if ($updated -ne $current) {
        Backup-FileIfChanged -Path $ProfilePath -NewContent $updated
        Write-Utf8NoBom -Path $ProfilePath -Content $updated
        Write-Ok "Merged Oh My Posh block into: $ProfilePath"
    } else {
        Write-Ok "PowerShell profile already up to date: $ProfilePath"
    }
}

function Resolve-PwshCommandLine {
    if (-not $SkipCommandProbe) {
        $cmd = Get-Command pwsh -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source) {
            return ('"' + $cmd.Source + '" -NoLogo')
        }
    }
    $storePwsh = Join-MultiPath @($LocalAppDataDir, "Microsoft", "WindowsApps", "Microsoft.PowerShell_8wekyb3d8bbwe", "pwsh.exe")
    if (Test-Path $storePwsh) {
        return ('"' + $storePwsh + '" -NoLogo')
    }
    $programPwsh = Join-MultiPath @($env:ProgramFiles, "PowerShell", "7", "pwsh.exe")
    if ($programPwsh -and (Test-Path $programPwsh)) {
        return ('"' + $programPwsh + '" -NoLogo')
    }
    return "pwsh.exe -NoLogo"
}

function Resolve-WtSettingsTarget {
    if (-not [string]::IsNullOrWhiteSpace($WtSettingsPath)) {
        return $WtSettingsPath
    }
    $candidates = @(
        (Join-MultiPath @($LocalAppDataDir, "Packages", "Microsoft.WindowsTerminal_8wekyb3d8bbwe", "LocalState", "settings.json")),
        (Join-MultiPath @($LocalAppDataDir, "Packages", "Microsoft.WindowsTerminalPreview_8wekyb3d8bbwe", "LocalState", "settings.json")),
        (Join-MultiPath @($LocalAppDataDir, "Microsoft", "Windows Terminal", "settings.json"))
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    return $candidates[0]
}

function Ensure-JsonProperty {
    param(
        [PSCustomObject]$Obj,
        [string]$Name,
        $Value
    )
    if ($null -eq $Obj.PSObject.Properties[$Name]) {
        $Obj | Add-Member -NotePropertyName $Name -NotePropertyValue $Value
    } else {
        $Obj.$Name = $Value
    }
}

function Merge-WindowsTerminalSettings {
    param([string]$TemplatePath)
    $targetWt = Resolve-WtSettingsTarget
    $pwshGuid = "{574e775e-4f2a-5b96-ac1e-a2962a402336}"
    $pwshCmd  = Resolve-PwshCommandLine

    $templateObj = ([System.IO.File]::ReadAllText($TemplatePath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
    $templatePwsh = $null
    foreach ($p in $templateObj.profiles.list) {
        if ($p.guid -eq $pwshGuid) { $templatePwsh = $p; break }
    }
    $templatePwsh.commandline = $pwshCmd

    if (-not (Test-Path $targetWt)) {
        $jsonOut = $templateObj | ConvertTo-Json -Depth 12
        Write-Utf8NoBom -Path $targetWt -Content ($jsonOut + "`r`n")
        Write-Ok "Created Windows Terminal settings: $targetWt"
        return
    }

    $raw = [System.IO.File]::ReadAllText($targetWt, [System.Text.Encoding]::UTF8)
    try {
        $wt = $raw | ConvertFrom-Json
    } catch {
        Write-WarnLine "Existing Windows Terminal settings.json could not be parsed cleanly; writing backup & applying clean template."
        Backup-FileIfChanged -Path $targetWt
        $jsonOut = $templateObj | ConvertTo-Json -Depth 12
        Write-Utf8NoBom -Path $targetWt -Content ($jsonOut + "`r`n")
        return
    }

    Ensure-JsonProperty -Obj $wt -Name "defaultProfile" -Value $pwshGuid
    Ensure-JsonProperty -Obj $wt -Name "copyFormatting" -Value "none"
    if ($null -eq $wt.PSObject.Properties["profiles"]) {
        $wt | Add-Member -NotePropertyName "profiles" -NotePropertyValue ([PSCustomObject]@{ defaults = [PSCustomObject]@{}; list = @() })
    }
    if ($null -eq $wt.profiles.PSObject.Properties["defaults"]) {
        $wt.profiles | Add-Member -NotePropertyName "defaults" -NotePropertyValue ([PSCustomObject]@{})
    }
    if ($null -eq $wt.profiles.defaults.PSObject.Properties["font"]) {
        $wt.profiles.defaults | Add-Member -NotePropertyName "font" -NotePropertyValue ([PSCustomObject]@{ face = "FiraCode Nerd Font" })
    } else {
        Ensure-JsonProperty -Obj $wt.profiles.defaults.font -Name "face" -Value "FiraCode Nerd Font"
    }

    $list = @()
    if ($wt.profiles.list) { $list = @($wt.profiles.list) }
    $foundPwsh = $false
    for ($i = 0; $i -lt $list.Count; $i++) {
        $item = $list[$i]
        if (($item.guid -eq $pwshGuid) -or ($item.source -eq "Windows.Terminal.PowershellCore")) {
            Ensure-JsonProperty -Obj $item -Name "guid" -Value $pwshGuid
            Ensure-JsonProperty -Obj $item -Name "name" -Value "/~"
            Ensure-JsonProperty -Obj $item -Name "icon" -Value $templatePwsh.icon
            Ensure-JsonProperty -Obj $item -Name "commandline" -Value $pwshCmd
            Ensure-JsonProperty -Obj $item -Name "hidden" -Value $false
            Ensure-JsonProperty -Obj $item -Name "source" -Value "Windows.Terminal.PowershellCore"
            Ensure-JsonProperty -Obj $item -Name "font" -Value ([PSCustomObject]@{
                face   = "FiraCode Nerd Font Mono"
                size   = 10
                weight = "semi-bold"
            })
            $foundPwsh = $true
            break
        }
    }
    if (-not $foundPwsh) {
        $list += $templatePwsh
    }
    $wt.profiles.list = $list

    # Merge keybindings without deleting user's custom keybindings
    $kbList = @()
    if ($wt.PSObject.Properties["keybindings"] -and $wt.keybindings) {
        $kbList = @($wt.keybindings)
    }
    foreach ($tkb in $templateObj.keybindings) {
        $exists = $false
        foreach ($ekb in $kbList) {
            if (($ekb.keys -eq $tkb.keys) -or ($ekb.id -eq $tkb.id)) {
                $exists = $true
                break
            }
        }
        if (-not $exists) { $kbList += $tkb }
    }
    Ensure-JsonProperty -Obj $wt -Name "keybindings" -Value $kbList

    $mergedJson = ($wt | ConvertTo-Json -Depth 12) + "`r`n"
    Backup-FileIfChanged -Path $targetWt -NewContent $mergedJson
    Write-Utf8NoBom -Path $targetWt -Content $mergedJson
    Write-Ok "Merged Windows Terminal profile '/~' & FiraCode Nerd Font -> $targetWt"
}

function Merge-IdeUserSettings {
    param([string]$SettingsPath)
    if (-not $SettingsPath) { return }
    $parent = Split-Path -Parent $SettingsPath
    if (-not (Test-Path $parent)) { return }

    $obj = [PSCustomObject]@{}
    if (Test-Path $SettingsPath) {
        $raw = [System.IO.File]::ReadAllText($SettingsPath, [System.Text.Encoding]::UTF8)
        if (-not [string]::IsNullOrWhiteSpace($raw)) {
            try {
                # Strip single-line // comments outside strings best-effort if simple JSONC
                $clean = [regex]::Replace($raw, '(?m)^\s*//.*$', '')
                $obj = $clean | ConvertFrom-Json
            } catch {
                Write-WarnLine "Skipped IDE settings merge (non-standard JSONC): $SettingsPath"
                return
            }
        }
    }

    Ensure-JsonProperty -Obj $obj -Name "terminal.integrated.fontFamily" -Value "FiraCode Nerd Font"
    if (Test-ToolAvailable -CommandName "pwsh" -FallbackPaths @(
        (Join-MultiPath @($LocalAppDataDir, "Microsoft", "WindowsApps", "Microsoft.PowerShell_8wekyb3d8bbwe", "pwsh.exe")),
        (Join-MultiPath @($env:ProgramFiles, "PowerShell", "7", "pwsh.exe"))
    )) {
        Ensure-JsonProperty -Obj $obj -Name "terminal.integrated.defaultProfile.windows" -Value "PowerShell"
    }

    $jsonOut = ($obj | ConvertTo-Json -Depth 12) + "`r`n"
    Backup-FileIfChanged -Path $SettingsPath -NewContent $jsonOut
    Write-Utf8NoBom -Path $SettingsPath -Content $jsonOut
    Write-Ok "Merged IDE terminal settings -> $SettingsPath"
}

function Install-AntigravityAssets {
    param(
        [string]$SourceRoot,
        $Detected
    )
    $agSource = Join-Path $SourceRoot "antigravity"
    $geminiRoot = Join-Path $TargetHome ".gemini"
    $configRoot = Join-Path $geminiRoot "config"

    Write-Step "Installing Antigravity Rules, Skills & Plugins into $geminiRoot..."
    Copy-FileSafe -Source (Join-Path $agSource "AGENTS.md") -Destination (Join-Path $geminiRoot "AGENTS.md") -BackupExisting
    Copy-FileSafe -Source (Join-Path $agSource "README.md") -Destination (Join-Path $geminiRoot "README.md")

    # Rules -> ~/.gemini/config/rules AND ~/.gemini/rules
    Copy-DirectoryTree -SourceDir (Join-Path $agSource "rules") -DestDir (Join-Path $configRoot "rules")
    Copy-DirectoryTree -SourceDir (Join-Path $agSource "rules") -DestDir (Join-Path $geminiRoot "rules")

    # Skills -> ~/.gemini/config/skills/<name>/SKILL.md AND mirror ~/.gemini/skills/<name>/skill.md
    $srcSkills = Join-Path $agSource "skills"
    $dstConfigSkills = Join-Path $configRoot "skills"
    $dstCliSkills = Join-Path $geminiRoot "skills"
    Ensure-Dir $dstConfigSkills
    Ensure-Dir $dstCliSkills

    $skillDirs = @(Get-ChildItem -LiteralPath $srcSkills -Directory)
    foreach ($sd in $skillDirs) {
        $skillName = $sd.Name
        $cfgTarget = Join-Path $dstConfigSkills $skillName
        $cliTarget = Join-Path $dstCliSkills $skillName
        Copy-DirectoryTree -SourceDir $sd.FullName -DestDir $cfgTarget
        Copy-DirectoryTree -SourceDir $sd.FullName -DestDir $cliTarget
        if (-not $DryRun) {
            $upperCli = Join-Path $cliTarget "SKILL.md"
            $lowerCli = Join-Path $cliTarget "skill.md"
            if (Test-Path $upperCli) {
                Move-Item -Force -Path $upperCli -Destination $lowerCli
            }
        }
    }

    # Plugins -> ~/.gemini/config/plugins/<pack>/
    $srcPlugins = Join-Path $agSource "plugins"
    Copy-DirectoryTree -SourceDir $srcPlugins -DestDir (Join-Path $configRoot "plugins")

    if ($Workspace -and -not [string]::IsNullOrWhiteSpace($Workspace)) {
        Write-Step "Installing workspace-scoped .agents/ into $Workspace..."
        $wsAgents = Join-Path $Workspace ".agents"
        Copy-FileSafe -Source (Join-Path $agSource "AGENTS.md") -Destination (Join-Path $wsAgents "AGENTS.md")
        Copy-DirectoryTree -SourceDir (Join-Path $agSource "rules") -DestDir (Join-Path $wsAgents "rules")
        Copy-DirectoryTree -SourceDir $srcSkills -DestDir (Join-Path $wsAgents "skills")
        Copy-DirectoryTree -SourceDir $srcPlugins -DestDir (Join-Path $wsAgents "plugins")
        Write-Ok "Workspace .agents/ synced at $wsAgents"
    }

    $pluginDirs = @(Get-ChildItem -LiteralPath $srcPlugins -Directory)
    $pluginSkillCount = 0
    foreach ($pd in $pluginDirs) {
        $psDir = Join-Path $pd.FullName "skills"
        if (Test-Path $psDir) {
            $pluginSkillCount += @(Get-ChildItem -LiteralPath $psDir -Directory).Count
        }
    }
    $ruleCount = @(Get-ChildItem -LiteralPath (Join-Path $agSource "rules") -Filter "*.md" -File).Count
    Write-Ok "Installed $($skillDirs.Count) Global Core Skills, $($pluginDirs.Count) Plugins ($pluginSkillCount skills), $ruleCount Rules & AGENTS.md"
}

if ($LoadFunctionsOnly) { return }

# ---------------- Main Execution ----------------
$tempBootstrapDir = ""
try {
    $sourceRoot = $PSScriptRoot
    if ([string]::IsNullOrWhiteSpace($sourceRoot) -and -not [string]::IsNullOrWhiteSpace($env:BETTER_SKILL_SOURCE_DIR)) {
        $sourceRoot = $env:BETTER_SKILL_SOURCE_DIR
    }
    if ([string]::IsNullOrWhiteSpace($sourceRoot) -or -not (Test-Path (Join-Path $sourceRoot "antigravity"))) {
        Write-Step "Bootstrapping Better-Skill bundle from GitHub..."
        $tempBootstrapDir = Join-Path $env:TEMP ("BetterSkill-" + [guid]::NewGuid().ToString("N"))
        Ensure-Dir $tempBootstrapDir
        $zipFile = Join-Path $tempBootstrapDir "bundle.zip"
        if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
            & curl.exe -fSL --retry 2 -o $zipFile $RepoZipUrl
            if ($LASTEXITCODE -ne 0 -or -not (Test-Path $zipFile)) {
                throw "Failed to download Better-Skill bundle via curl.exe (exit $LASTEXITCODE)"
            }
        } else {
            Invoke-WebRequest -Uri $RepoZipUrl -OutFile $zipFile -UseBasicParsing
        }
        Expand-ZipArchiveNative -ZipPath $zipFile -DestinationDir $tempBootstrapDir
        Unblock-TreeFiles -RootDir $tempBootstrapDir
        $extracted = Get-ChildItem -LiteralPath $tempBootstrapDir -Directory | Select-Object -First 1
        if (-not $extracted) { throw "Failed to extract Better-Skill repository archive." }
        $sourceRoot = $extracted.FullName
    }

    $detectScript = Join-MultiPath @($sourceRoot, "scripts", "detect-antigravity.ps1")
    $detected = Invoke-ScriptInMemory -ScriptPath $detectScript -Arguments @{
        TargetHome       = $TargetHome
        AppDataDir       = $AppDataDir
        LocalAppDataDir  = $LocalAppDataDir
        SkipCommandProbe = [bool]$SkipCommandProbe
    }

    Write-Step "Detected Antigravity surfaces on Windows:"
    Write-Host ("  - Antigravity CLI               : {0}" -f $detected.CliDetected)
    Write-Host ("  - Antigravity Desktop App (2.0) : {0}" -f $detected.AppDetected)
    Write-Host ("  - Antigravity IDE               : {0}" -f $detected.IdeDetected)
    Write-Host ("  - VS Code + Antigravity Ext     : {0} (VS Code installed: {1})" -f $detected.VsCodeAntigravityExtension, $detected.VsCodeInstalled)
    if (-not $detected.HasAnySurface) {
        Write-WarnLine "No existing Antigravity surface detected; pre-configuring global ~/.gemini/ for first launch."
    }

    if (-not $TerminalOnly) {
        Install-AntigravityAssets -SourceRoot $sourceRoot -Detected $detected
    }

    if (-not $SkillsOnly) {
        if (-not $SkipPackageInstall) {
            $wtBundleUrl = "https://github.com/microsoft/terminal/releases/download/v1.25.3131.0/Microsoft.WindowsTerminal_1.25.3131.0_8wekyb3d8bbwe.msixbundle"
            $pwshBundleUrl = "https://github.com/PowerShell/PowerShell/releases/download/v7.7.0/PowerShell-7.7.0.msixbundle"

            if (-not $DryRun) {
                Install-WingetPackageIfMissing -CommandName "git" -WingetId "Git.Git" -DisplayName "Git" | Out-Null
            }
            Install-MsixBundleIfNeeded `
                -DisplayName "Windows Terminal 1.25.3131.0" `
                -AppxName "Microsoft.WindowsTerminal" `
                -MinVersion ([version]"1.25.3131.0") `
                -BundleUrl $wtBundleUrl `
                -WingetId "Microsoft.WindowsTerminal" `
                -CommandName "wt" `
                -FallbackPaths @((Join-MultiPath @($LocalAppDataDir, "Microsoft", "WindowsApps", "wt.exe"))) | Out-Null

            Install-MsixBundleIfNeeded `
                -DisplayName "PowerShell 7.7.0" `
                -AppxName "Microsoft.PowerShell" `
                -MinVersion ([version]"7.7.0.0") `
                -BundleUrl $pwshBundleUrl `
                -WingetId "Microsoft.PowerShell" `
                -CommandName "pwsh" `
                -FallbackPaths @(
                    (Join-MultiPath @($LocalAppDataDir, "Microsoft", "WindowsApps", "Microsoft.PowerShell_8wekyb3d8bbwe", "pwsh.exe")),
                    (Join-MultiPath @($env:ProgramFiles, "PowerShell", "7", "pwsh.exe"))
                ) | Out-Null

            if (-not $DryRun) {
                $ompOk = Install-WingetPackageIfMissing -CommandName "oh-my-posh" -WingetId "JanDeDobbeleer.OhMyPosh" -DisplayName "Oh My Posh" -FallbackPaths @(
                    (Join-MultiPath @($LocalAppDataDir, "Programs", "oh-my-posh", "bin", "oh-my-posh.exe"))
                )
                if (-not $ompOk) {
                    try {
                        Write-Step "Trying official Oh My Posh installer fallback..."
                        Invoke-RestMethod https://ohmyposh.dev/install.ps1 | Invoke-Expression
                        Refresh-ProcessPath
                    } catch {
                        Write-WarnLine "Oh My Posh fallback failed: $($_.Exception.Message)"
                    }
                }
                Install-FiraCodeNerdFont
                Ensure-CurrentUserExecutionPolicy
            }
        }

        $termSrc = Join-Path $sourceRoot "terminal"
        $ompDst = Join-MultiPath @($TargetHome, ".config", "oh-my-posh", "custom.omp.json")
        Copy-FileSafe -Source (Join-MultiPath @($termSrc, "oh-my-posh", "custom.omp.json")) -Destination $ompDst -BackupExisting
        Write-Ok "Installed Oh My Posh theme -> $ompDst"

        $pwshProfDst = Join-MultiPath @($TargetHome, "Documents", "PowerShell", "Microsoft.PowerShell_profile.ps1")
        $winPsProfDst = Join-MultiPath @($TargetHome, "Documents", "WindowsPowerShell", "Microsoft.PowerShell_profile.ps1")
        Merge-ProfileFile -ProfilePath $pwshProfDst -TemplatePath (Join-MultiPath @($termSrc, "powershell", "Microsoft.PowerShell_profile.ps1"))
        Merge-ProfileFile -ProfilePath $winPsProfDst -TemplatePath (Join-MultiPath @($termSrc, "windows-powershell", "Microsoft.PowerShell_profile.ps1"))

        Merge-WindowsTerminalSettings -TemplatePath (Join-MultiPath @($termSrc, "windows-terminal", "settings.template.json"))
        Merge-IdeUserSettings -SettingsPath $detected.VsCodeSettingsPath
        Merge-IdeUserSettings -SettingsPath $detected.AntigravitySettingsPath
    }

    if (-not $TerminalOnly -and -not $SkipVerify -and -not $DryRun) {
        $validator = Join-MultiPath @($TargetHome, ".gemini", "config", "skills", "skill-architect-generator", "scripts", "validate_skills.ps1")
        if (Test-Path $validator) {
            Write-Step "Running post-install skill & plugin validation..."
            $valRes = Invoke-ExternalScriptBypassPolicy -ScriptPath $validator -Arguments @{
                PrimaryRoot = (Join-MultiPath @($TargetHome, ".gemini", "config", "skills"))
                MirrorRoot  = (Join-MultiPath @($TargetHome, ".gemini", "skills"))
                PluginsRoot = (Join-MultiPath @($TargetHome, ".gemini", "config", "plugins"))
                BuiltinRoot = ""
            }
            foreach ($line in $valRes.Output) {
                Write-Host $line
            }
            if ($valRes.ExitCode -ne 0) {
                throw "Post-install skill validation failed with exit code $($valRes.ExitCode)"
            }
        }
    }

    Write-Step "Done! Restart your terminal / Antigravity / VS Code to activate everything."
} finally {
    if ($tempBootstrapDir -and (Test-Path $tempBootstrapDir)) {
        Remove-Item -Recurse -Force $tempBootstrapDir -ErrorAction SilentlyContinue
    }
}
