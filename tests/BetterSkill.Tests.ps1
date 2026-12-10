$RepoRoot = Split-Path -Parent $PSScriptRoot
$DetectScript = Join-Path $RepoRoot "scripts\detect-antigravity.ps1"
$InstallScript = Join-Path $RepoRoot "install.ps1"
$ValidatorScript = Join-Path $RepoRoot "antigravity\skills\skill-architect-generator\scripts\validate_skills.ps1"

Describe "Better-Skill Repository & Windows Installer" {
    Context "AC-01: Packaged Antigravity Assets Integrity" {
        It "validates all 27 global skills and 7 plugins (42 skills) with 0 errors" {
            $skillsDir = Join-Path $RepoRoot "antigravity\skills"
            $pluginsDir = Join-Path $RepoRoot "antigravity\plugins"
            & $ValidatorScript -PrimaryRoot $skillsDir -MirrorRoot "" -PluginsRoot $pluginsDir -BuiltinRoot "" | Out-Null
            $LASTEXITCODE | Should Be 0
        }

        It "contains all 10 rules, AGENTS.md, and terminal templates" {
            $rulesCount = (Get-ChildItem (Join-Path $RepoRoot "antigravity\rules") -Filter "*.md").Count
            $rulesCount | Should Be 10
            (Join-Path $RepoRoot "antigravity\AGENTS.md") | Should Exist
            (Join-Path $RepoRoot "antigravity\skills\ponytail\SKILL.md") | Should Exist
            (Join-Path $RepoRoot "antigravity\skills\ponytail-review\SKILL.md") | Should Exist
            (Join-Path $RepoRoot "antigravity\rules\ponytail.md") | Should Exist
            (Join-Path $RepoRoot "terminal\oh-my-posh\custom.omp.json") | Should Exist
            (Join-Path $RepoRoot "terminal\powershell\Microsoft.PowerShell_profile.ps1") | Should Exist
            (Join-Path $RepoRoot "terminal\windows-powershell\Microsoft.PowerShell_profile.ps1") | Should Exist
            (Join-Path $RepoRoot "terminal\windows-terminal\settings.template.json") | Should Exist
        }
    }

    Context "AC-08: Secret & PII Hygiene Scan" {
        It "contains no hardcoded personal user paths, real emails, private keys, or DB/log files" {
            $forbiddenFiles = Get-ChildItem $RepoRoot -Recurse -File | Where-Object {
                $_.FullName -notmatch '\\\.git\\' -and
                $_.Extension -in @('.env', '.db', '.sqlite', '.log', '.pem', '.key')
            }
            $forbiddenFiles.Count | Should Be 0

            $textFiles = Get-ChildItem $RepoRoot -Recurse -File | Where-Object {
                $_.FullName -notmatch '\\\.git\\' -and
                $_.FullName -notmatch '\\tests\\' -and
                $_.FullName -notmatch '\\\.specify\\' -and
                $_.FullName -notmatch '\\\.antigravity\\'
            }
            $hits = $textFiles | Select-String -Pattern 'C:\\Users\\lehie|C:\\Users\\ad|0mxlinh|haimtts|(?m)^-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{20,}|sk_live_[A-Za-z0-9]{16,}|AIzaSy[A-Za-z0-9_-]{20,}' -AllMatches
            if ($hits) {
                $msg = ($hits | ForEach-Object { "$($_.Path):$($_.LineNumber)" }) -join "; "
                throw "Found forbidden pattern in: $msg"
            }
        }
    }

    Context "AC-02: Antigravity Surface Detection" {
        It "detects CLI, App, IDE, and VS Code extension accurately in isolated home" {
            (Test-Path $DetectScript) | Should Be $true
            $sandbox = Join-Path $TestDrive "detect-all"
            $fakeHome = Join-Path $sandbox "home"
            $fakeAppData = Join-Path $sandbox "appdata"
            $fakeLocalAppData = Join-Path $sandbox "localappdata"
            New-Item -ItemType Directory -Force (Join-Path $fakeHome ".gemini\antigravity-cli") | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeHome ".gemini\antigravity") | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeHome ".gemini\antigravity-ide") | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeHome ".vscode\extensions\google.antigravity-1.2.0") | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeAppData "Antigravity\User") | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeAppData "Code\User") | Out-Null
            New-Item -ItemType Directory -Force $fakeLocalAppData | Out-Null

            $res = & $DetectScript -TargetHome $fakeHome -AppDataDir $fakeAppData -LocalAppDataDir $fakeLocalAppData -SkipCommandProbe
            $res.CliDetected | Should Be $true
            $res.AppDetected | Should Be $true
            $res.IdeDetected | Should Be $true
            $res.VsCodeInstalled | Should Be $true
            $res.VsCodeAntigravityExtension | Should Be $true
        }

        It "returns false cleanly on a brand-new machine with zero surfaces" {
            $sandbox = Join-Path $TestDrive "detect-none"
            $fakeHome = Join-Path $sandbox "home"
            $fakeAppData = Join-Path $sandbox "appdata"
            $fakeLocalAppData = Join-Path $sandbox "localappdata"
            New-Item -ItemType Directory -Force $fakeHome | Out-Null

            $res = & $DetectScript -TargetHome $fakeHome -AppDataDir $fakeAppData -LocalAppDataDir $fakeLocalAppData -SkipCommandProbe
            $res.CliDetected | Should Be $false
            $res.AppDetected | Should Be $false
            $res.IdeDetected | Should Be $false
            $res.VsCodeAntigravityExtension | Should Be $false
        }
    }

    Context "AC-03, AC-04, AC-05, AC-07: Sandbox Install, Safe Merge, Idempotency & Workspace" {
        It "installs all skills/rules/plugins, safely merges Windows Terminal & VS Code, and preserves user data across 2 runs" {
            (Test-Path $InstallScript) | Should Be $true
            $sandbox = Join-Path $TestDrive "install-sandbox"
            $fakeHome = Join-Path $sandbox "home"
            $fakeAppData = Join-Path $sandbox "appdata"
            $fakeLocalAppData = Join-Path $sandbox "localappdata"
            $fakeWtDir = Join-Path $fakeLocalAppData "Packages\Microsoft.WindowsTerminal_8wekyb3d8bbwe\LocalState"
            $fakeWt = Join-Path $fakeWtDir "settings.json"
            $fakeVsCodeSettings = Join-Path $fakeAppData "Code\User\settings.json"
            $fakeWorkspace = Join-Path $sandbox "my-project"

            New-Item -ItemType Directory -Force $fakeWtDir | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeAppData "Code\User") | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeHome ".vscode\extensions\google.antigravity-0.1.0") | Out-Null
            New-Item -ItemType Directory -Force (Join-Path $fakeHome "Documents\PowerShell") | Out-Null
            New-Item -ItemType Directory -Force $fakeWorkspace | Out-Null

            # Seed pre-existing WT settings with Ubuntu + custom keybinding
            $existingWt = @'
{
  "defaultProfile": "{c6f74b21-f533-5be9-b155-2fbe36596bca}",
  "keybindings": [
    { "id": "User.CustomAction", "keys": "alt+f4" }
  ],
  "profiles": {
    "defaults": {},
    "list": [
      {
        "guid": "{c6f74b21-f533-5be9-b155-2fbe36596bca}",
        "name": "Ubuntu",
        "source": "Microsoft.WSL"
      }
    ]
  }
}
'@
            [System.IO.File]::WriteAllText($fakeWt, $existingWt, [System.Text.UTF8Encoding]::new($false))
            [System.IO.File]::WriteAllText($fakeVsCodeSettings, '{"editor.fontSize": 14}', [System.Text.UTF8Encoding]::new($false))

            $pwshProfile = Join-Path $fakeHome "Documents\PowerShell\Microsoft.PowerShell_profile.ps1"
            [System.IO.File]::WriteAllText($pwshProfile, "Set-Alias ll Get-ChildItem`n", [System.Text.UTF8Encoding]::new($false))

            # Run 1
            & $InstallScript -TargetHome $fakeHome -AppDataDir $fakeAppData -LocalAppDataDir $fakeLocalAppData -WtSettingsPath $fakeWt -Workspace $fakeWorkspace -SkipPackageInstall -SkipCommandProbe
            $LASTEXITCODE | Should Be 0

            # Run 2 (idempotency check)
            & $InstallScript -TargetHome $fakeHome -AppDataDir $fakeAppData -LocalAppDataDir $fakeLocalAppData -WtSettingsPath $fakeWt -Workspace $fakeWorkspace -SkipPackageInstall -SkipCommandProbe
            $LASTEXITCODE | Should Be 0

            # Verify skills, rules, plugins, workspace
            (Get-ChildItem (Join-Path $fakeHome ".gemini\config\skills") -Directory).Count | Should Be 27
            (Get-ChildItem (Join-Path $fakeHome ".gemini\skills") -Directory).Count | Should Be 27
            (Get-ChildItem (Join-Path $fakeHome ".gemini\config\rules") -Filter "*.md").Count | Should Be 10
            (Get-ChildItem (Join-Path $fakeHome ".gemini\rules") -Filter "*.md").Count | Should Be 10
            (Get-ChildItem (Join-Path $fakeHome ".gemini\config\plugins") -Directory).Count | Should Be 7
            (Join-Path $fakeHome ".gemini\AGENTS.md") | Should Exist
            (Join-Path $fakeWorkspace ".agents\skills") | Should Exist
            (Join-Path $fakeWorkspace ".agents\rules") | Should Exist
            (Join-Path $fakeWorkspace ".agents\plugins") | Should Exist
            (Join-Path $fakeWorkspace ".agents\AGENTS.md") | Should Exist

            # Validate installed skills via validator
            & $ValidatorScript -PrimaryRoot (Join-Path $fakeHome ".gemini\config\skills") -MirrorRoot (Join-Path $fakeHome ".gemini\skills") -PluginsRoot (Join-Path $fakeHome ".gemini\config\plugins") -BuiltinRoot "" | Out-Null
            $LASTEXITCODE | Should Be 0

            # Verify OMP theme & idempotent profile
            (Join-Path $fakeHome ".config\oh-my-posh\custom.omp.json") | Should Exist
            $profText = [System.IO.File]::ReadAllText($pwshProfile)
            $profText | Should Match "Set-Alias ll Get-ChildItem"
            ([regex]::Matches($profText, ">>> Better-Skill Oh My Posh >>>")).Count | Should Be 1

            # Verify WT safe merge + backup + no hardcoded username
            @(Get-ChildItem $fakeWtDir -Filter "settings.json.bak.*").Count | Should BeGreaterThan 0
            $mergedWt = Get-Content $fakeWt -Raw | ConvertFrom-Json
            $mergedWt.defaultProfile | Should Be "{574e775e-4f2a-5b96-ac1e-a2962a402336}"
            $mergedWt.profiles.defaults.font.face | Should Be "FiraCode Nerd Font"
            @($mergedWt.profiles.list | Where-Object { $_.name -eq "Ubuntu" }).Count | Should Be 1
            $pwshProf = $mergedWt.profiles.list | Where-Object { $_.guid -eq "{574e775e-4f2a-5b96-ac1e-a2962a402336}" }
            $pwshProf.name | Should Be "/~"
            $pwshProf.font.face | Should Be "FiraCode Nerd Font Mono"
            $pwshProf.font.size | Should Be 10
            $pwshProf.font.weight | Should Be "semi-bold"
            $pwshProf.commandline | Should Not Match "C:\\Users\\lehie"
            @($mergedWt.keybindings | Where-Object { $_.keys -eq "alt+f4" }).Count | Should Be 1
            @($mergedWt.keybindings | Where-Object { $_.keys -eq "ctrl+v" }).Count | Should Be 1

            # Verify VS Code settings merge preserved existing settings + backup
            @(Get-ChildItem (Join-Path $fakeAppData "Code\User") -Filter "settings.json.bak.*").Count | Should BeGreaterThan 0
            $mergedVs = Get-Content $fakeVsCodeSettings -Raw | ConvertFrom-Json
            $mergedVs.'editor.fontSize' | Should Be 14
            $mergedVs.'terminal.integrated.fontFamily' | Should Be "FiraCode Nerd Font"
        }
    }

    Context "AC-09: Windows-Only MSIX Bundle (Pwsh 7.7.0 & WT 1.25.3131.0)" {
        It "configures exact GitHub .msixbundle URLs and Add-AppxPackage version checks in install.ps1" {
            $psContent = [System.IO.File]::ReadAllText($InstallScript, [System.Text.Encoding]::UTF8)
            $psContent | Should Match "https://github\.com/PowerShell/PowerShell/releases/download/v7\.7\.0/PowerShell-7\.7\.0\.msixbundle"
            $psContent | Should Match "https://github\.com/microsoft/terminal/releases/download/v1\.25\.3131\.0/Microsoft\.WindowsTerminal_1\.25\.3131\.0_8wekyb3d8bbwe\.msixbundle"
            $psContent | Should Match "Add-AppxPackage"
        }

        It "reports version-aware package plan cleanly in -DryRun mode" {
            $dryOut = (& $InstallScript -DryRun *>&1 | Out-String)
            $LASTEXITCODE | Should Be 0
            $dryOut | Should Match "PowerShell 7\.7\.0"
            $dryOut | Should Match "Windows Terminal 1\.25\.3131\.0"
        }
    }

    Context "AC-10: ExecutionPolicy = Restricted (irm | iex Reproduction)" {
        It "runs detect-antigravity.ps1 and validate_skills.ps1 cleanly under -ExecutionPolicy Restricted via in-memory Invoke-Expression" {
            $sandbox = Join-Path $TestDrive "restricted-iex"
            $fakeHome = Join-Path $sandbox "home"
            $fakeAppData = Join-Path $sandbox "appdata"
            $fakeLocalAppData = Join-Path $sandbox "localappdata"
            $fakeWt = Join-Path $fakeLocalAppData "Packages\Microsoft.WindowsTerminal_8wekyb3d8bbwe\LocalState\settings.json"
            New-Item -ItemType Directory -Force $fakeHome | Out-Null
            New-Item -ItemType Directory -Force $fakeAppData | Out-Null
            New-Item -ItemType Directory -Force $fakeLocalAppData | Out-Null

            $winPs = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
            $prevSrc = $env:BETTER_SKILL_SOURCE_DIR
            $prevInstaller = $env:BS_TEST_INSTALLER
            $prevHome = $env:BS_TEST_HOME
            $prevApp = $env:BS_TEST_APPDATA
            $prevLocal = $env:BS_TEST_LOCALAPPDATA
            $prevWt = $env:BS_TEST_WT
            try {
                $env:BETTER_SKILL_SOURCE_DIR = $RepoRoot
                $env:BS_TEST_INSTALLER = $InstallScript
                $env:BS_TEST_HOME = $fakeHome
                $env:BS_TEST_APPDATA = $fakeAppData
                $env:BS_TEST_LOCALAPPDATA = $fakeLocalAppData
                $env:BS_TEST_WT = $fakeWt

                $runner = @'
$ErrorActionPreference = 'Stop'
$code = [System.IO.File]::ReadAllText($env:BS_TEST_INSTALLER, [System.Text.Encoding]::UTF8)
$sb = [scriptblock]::Create($code)
& $sb -TargetHome $env:BS_TEST_HOME -AppDataDir $env:BS_TEST_APPDATA -LocalAppDataDir $env:BS_TEST_LOCALAPPDATA -WtSettingsPath $env:BS_TEST_WT -SkipPackageInstall -SkipCommandProbe
'@
                $encoded = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($runner))
                $out = (& $winPs -NoProfile -NonInteractive -ExecutionPolicy Restricted -EncodedCommand $encoded *>&1 | Out-String)
                $exitCode = $LASTEXITCODE
            } finally {
                $env:BETTER_SKILL_SOURCE_DIR = $prevSrc
                $env:BS_TEST_INSTALLER = $prevInstaller
                $env:BS_TEST_HOME = $prevHome
                $env:BS_TEST_APPDATA = $prevApp
                $env:BS_TEST_LOCALAPPDATA = $prevLocal
                $env:BS_TEST_WT = $prevWt
            }

            if ($exitCode -ne 0) {
                throw "Restricted iex execution failed (exit=$exitCode): $out"
            }
            $out | Should Not Match "running scripts is disabled|PSSecurityException"
            $out | Should Match "Summary: 27 global \+ 42 plugin skills \(7 plugins\) checked, .*0 errors"
            $out | Should Match "Done!"
        }

        It "extracts zip archives natively under -ExecutionPolicy Restricted without Microsoft.PowerShell.Archive" {
            $zipSandbox = Join-Path $TestDrive "restricted-zip"
            $srcDir = Join-Path $zipSandbox "src"
            $dstDir = Join-Path $zipSandbox "dst"
            $zipFile = Join-Path $zipSandbox "sample.zip"
            New-Item -ItemType Directory -Force (Join-Path $srcDir "sub") | Out-Null
            [System.IO.File]::WriteAllText((Join-Path $srcDir "sub\hello.txt"), "ok-restricted", [System.Text.UTF8Encoding]::new($false))
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            [System.IO.Compression.ZipFile]::CreateFromDirectory($srcDir, $zipFile)

            $winPs = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
            $prevInst = $env:BS_ZIP_INST
            $prevZip  = $env:BS_ZIP_FILE
            $prevDst  = $env:BS_ZIP_DST
            try {
                $env:BS_ZIP_INST = $InstallScript
                $env:BS_ZIP_FILE = $zipFile
                $env:BS_ZIP_DST  = $dstDir
                $runner = @'
$ErrorActionPreference = 'Stop'
$code = [System.IO.File]::ReadAllText($env:BS_ZIP_INST, [System.Text.Encoding]::UTF8)
. ([scriptblock]::Create($code)) -LoadFunctionsOnly
Expand-ZipArchiveNative -ZipPath $env:BS_ZIP_FILE -DestinationDir $env:BS_ZIP_DST
'@
                $encoded = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($runner))
                $zOut = (& $winPs -NoProfile -NonInteractive -ExecutionPolicy Restricted -EncodedCommand $encoded *>&1 | Out-String)
                $zExit = $LASTEXITCODE
            } finally {
                $env:BS_ZIP_INST = $prevInst
                $env:BS_ZIP_FILE = $prevZip
                $env:BS_ZIP_DST  = $prevDst
            }

            if ($zExit -ne 0) { throw "Native zip extraction failed under Restricted (exit=$zExit): $zOut" }
            (Join-Path $dstDir "sub\hello.txt") | Should Exist
            ([System.IO.File]::ReadAllText((Join-Path $dstDir "sub\hello.txt"))) | Should Be "ok-restricted"
        }
    }

    Context "AC-11: Persistent Windows Font Installation (TTF Parser, Registry & Self-Healing)" {
        function New-SyntheticTtfFile {
            param(
                [string]$Path,
                [string]$FullFontName
            )
            $ms = New-Object System.IO.MemoryStream
            $bw = New-Object System.IO.BinaryWriter($ms)
            function Write-U16BE([System.IO.BinaryWriter]$w, [uint16]$v) {
                $w.Write([byte](($v -shr 8) -band 0xFF))
                $w.Write([byte]($v -band 0xFF))
            }
            function Write-U32BE([System.IO.BinaryWriter]$w, [uint32]$v) {
                $w.Write([byte](($v -shr 24) -band 0xFF))
                $w.Write([byte](($v -shr 16) -band 0xFF))
                $w.Write([byte](($v -shr 8) -band 0xFF))
                $w.Write([byte]($v -band 0xFF))
            }

            $strBytes = [System.Text.Encoding]::BigEndianUnicode.GetBytes($FullFontName)
            $nameTableOffset = [uint32]28
            $nameTableLength = [uint32](6 + 12 + $strBytes.Length)

            # Offset table (12 bytes)
            Write-U32BE $bw 0x00010000
            Write-U16BE $bw 1
            Write-U16BE $bw 16
            Write-U16BE $bw 0
            Write-U16BE $bw 0

            # Table record for 'name' (16 bytes)
            $bw.Write([System.Text.Encoding]::ASCII.GetBytes("name"))
            Write-U32BE $bw 0
            Write-U32BE $bw $nameTableOffset
            Write-U32BE $bw $nameTableLength

            # 'name' table header (6 bytes)
            Write-U16BE $bw 0
            Write-U16BE $bw 1
            Write-U16BE $bw 18

            # NameRecord: platform=3 (Windows), encoding=1 (Unicode BMP), lang=0x0409 (en-US), nameID=4 (Full Font Name)
            Write-U16BE $bw 3
            Write-U16BE $bw 1
            Write-U16BE $bw 0x0409
            Write-U16BE $bw 4
            Write-U16BE $bw ([uint16]$strBytes.Length)
            Write-U16BE $bw 0

            # String storage
            $bw.Write($strBytes)
            $bw.Flush()
            [System.IO.File]::WriteAllBytes($Path, $ms.ToArray())
            $bw.Dispose()
            $ms.Dispose()
        }

        It "extracts internal TrueType Full Font Name from real Windows TTF and synthetic TTF" {
            . $InstallScript -LoadFunctionsOnly

            $consola = Join-Path $env:SystemRoot "Fonts\consola.ttf"
            if (Test-Path $consola) {
                $realName = Get-TrueTypeFontFullName -FontPath $consola
                $realName | Should Match "Consolas"
            }

            $synthPath = Join-Path $TestDrive "FiraCodeNerdFontMono-SemiBold.ttf"
            New-SyntheticTtfFile -Path $synthPath -FullFontName "FiraCode Nerd Font Mono SemiBold"
            (Get-TrueTypeFontFullName -FontPath $synthPath) | Should Be "FiraCode Nerd Font Mono SemiBold"
        }

        It "detects missing/broken font Registry, repairs with real TTF names, cleans stale keys, and supports both HKCU full-path and HKLM filename modes" {
            . $InstallScript -LoadFunctionsOnly

            $srcDir = Join-Path $TestDrive "font-src"
            $userFontDir = Join-Path $TestDrive "font-user"
            $sysFontDir = Join-Path $TestDrive "font-sys"
            New-Item -ItemType Directory -Force $srcDir | Out-Null
            New-Item -ItemType Directory -Force $userFontDir | Out-Null
            New-Item -ItemType Directory -Force $sysFontDir | Out-Null

            $fixtures = @(
                @{ File = "FiraCodeNerdFont-Regular.ttf";      Name = "FiraCode Nerd Font Regular" },
                @{ File = "FiraCodeNerdFontMono-Regular.ttf";  Name = "FiraCode Nerd Font Mono Regular" },
                @{ File = "FiraCodeNerdFontMono-SemiBold.ttf"; Name = "FiraCode Nerd Font Mono SemiBold" }
            )
            foreach ($fx in $fixtures) {
                New-SyntheticTtfFile -Path (Join-Path $srcDir $fx.File) -FullFontName $fx.Name
            }
            $srcFiles = Get-ChildItem -LiteralPath $srcDir -Filter "*.ttf"

            $guid = [guid]::NewGuid().ToString("N")
            $testRegUser = "HKCU:\Software\BetterSkillTest-$guid-User"
            $testRegSys  = "HKCU:\Software\BetterSkillTest-$guid-Sys"
            try {
                New-Item -Path $testRegUser -Force | Out-Null
                New-Item -Path $testRegSys -Force | Out-Null

                # Seed broken state: files copied on disk + stale broken filename-based registry key
                Copy-Item -Force (Join-Path $srcDir "*.ttf") $userFontDir
                New-ItemProperty -Path $testRegUser -Name "FiraCodeNerdFontMono-SemiBold (TrueType)" -Value (Join-Path $userFontDir "FiraCodeNerdFontMono-SemiBold.ttf") -PropertyType String -Force | Out-Null

                # Must detect broken state (self-healing trigger)
                (Test-FiraCodeFontRegistered -FontDir $userFontDir -RegistryPath $testRegUser -ExpectFullPath) | Should Be $false

                # Repair / register in Per-User (HKCU full path) mode
                Register-FontFiles -SourceFiles $srcFiles -FontDir $userFontDir -RegistryPath $testRegUser -StoreFullPath -SkipWin32Broadcast | Out-Null

                $propsUser = Get-ItemProperty -Path $testRegUser
                ($null -eq $propsUser.PSObject.Properties["FiraCodeNerdFontMono-SemiBold (TrueType)"]) | Should Be $true
                $propsUser."FiraCode Nerd Font Regular (TrueType)" | Should Be (Join-Path $userFontDir "FiraCodeNerdFont-Regular.ttf")
                $propsUser."FiraCode Nerd Font Mono Regular (TrueType)" | Should Be (Join-Path $userFontDir "FiraCodeNerdFontMono-Regular.ttf")
                $propsUser."FiraCode Nerd Font Mono SemiBold (TrueType)" | Should Be (Join-Path $userFontDir "FiraCodeNerdFontMono-SemiBold.ttf")
                (Test-FiraCodeFontRegistered -FontDir $userFontDir -RegistryPath $testRegUser -ExpectFullPath) | Should Be $true

                # Idempotency: second run stays valid
                Register-FontFiles -SourceFiles $srcFiles -FontDir $userFontDir -RegistryPath $testRegUser -StoreFullPath -SkipWin32Broadcast | Out-Null
                (Test-FiraCodeFontRegistered -FontDir $userFontDir -RegistryPath $testRegUser -ExpectFullPath) | Should Be $true

                # System-wide (HKLM filename-only) mode
                Register-FontFiles -SourceFiles $srcFiles -FontDir $sysFontDir -RegistryPath $testRegSys -SkipWin32Broadcast | Out-Null
                $propsSys = Get-ItemProperty -Path $testRegSys
                $propsSys."FiraCode Nerd Font Mono SemiBold (TrueType)" | Should Be "FiraCodeNerdFontMono-SemiBold.ttf"
                (Test-FiraCodeFontRegistered -FontDir $sysFontDir -RegistryPath $testRegSys) | Should Be $true
            } finally {
                if (Test-Path $testRegUser) { Remove-Item -Path $testRegUser -Recurse -Force -ErrorAction SilentlyContinue }
                if (Test-Path $testRegSys)  { Remove-Item -Path $testRegSys  -Recurse -Force -ErrorAction SilentlyContinue }
            }
        }
    }
}
