# Installs Guide2Achieve on Windows (or updates it) and opens it. No administrator rights needed.
#   irm https://raw.githubusercontent.com/Taresu/Guide2Achieve/main/install.ps1 | iex
# What it does: 1) installs uv, which brings Python, if missing; 2) installs the latest release of the app;
# 3) adds it to the Start menu; 4) opens it.
# Remove: uv tool uninstall guide2achieve; del "$([Environment]::GetFolderPath('Programs'))\Guide2Achieve.lnk"
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    $repo = 'Taresu/Guide2Achieve'
    $uvVersion = '0.14.0' # fixed, so a new uv installer never reaches this script unseen
    $portuguese = (Get-UICulture).Name -like 'pt*'

    function Say($en, $pt, $color = 'Gray') {
        if ($portuguese) { Write-Host $pt -ForegroundColor $color } else { Write-Host $en -ForegroundColor $color }
    }

    function Find-Uv {
        $found = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) { return $found.Source }
        $local = Join-Path $HOME '.local\bin\uv.exe'
        if (Test-Path $local) { return $local }
    }

    function Get-Source {
        if ($env:GUIDE2ACHIEVE_SOURCE) { return $env:GUIDE2ACHIEVE_SOURCE } # tests: a folder or another zip
        try {
            $tag = @(Invoke-RestMethod "https://api.github.com/repos/$repo/releases?per_page=1" | ForEach-Object { $_ })[0].tag_name
        } catch { $tag = $null }
        if ($tag) { return "https://github.com/$repo/archive/refs/tags/$tag.zip" }
        return "https://github.com/$repo/archive/refs/heads/main.zip"
    }

    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        $uv = Find-Uv
        if (-not $uv) {
            Say '[1/3] Installing uv, which brings Python...' '[1/3] Instalando o uv, que traz o Python...'
            powershell -NoProfile -ExecutionPolicy ByPass -Command "irm https://astral.sh/uv/$uvVersion/install.ps1 | iex" | Out-Null
            $uv = Find-Uv
            if (-not $uv) { throw 'uv: https://docs.astral.sh/uv/getting-started/installation/' }
        } else {
            Say '[1/3] uv is already installed.' '[1/3] O uv já está instalado.'
        }

        $folder = Join-Path (& $uv tool dir) 'guide2achieve'
        # Windows locks the files of a running program: an open copy of the app closes first and reopens below
        Get-Process -Name python, pythonw, guide2achieve -ErrorAction SilentlyContinue |
            Where-Object { $_.Path -and $_.Path.StartsWith("$folder\", 'OrdinalIgnoreCase') } | Stop-Process -Force

        Say '[2/3] Installing Guide2Achieve. The first time can take a few minutes...' '[2/3] Instalando o Guide2Achieve. Na primeira vez, pode levar alguns minutos...'
        & $uv tool install --quiet --force --reinstall --python 3.13 "guide2achieve @ $(Get-Source)"
        if ($LASTEXITCODE -ne 0) { throw "uv tool install: $LASTEXITCODE" }

        Say '[3/3] Adding it to the Start menu...' '[3/3] Criando o atalho no menu Iniciar...'
        $python = Join-Path $folder 'Scripts\pythonw.exe'
        $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Programs')) 'Guide2Achieve.lnk'))
        $shortcut.TargetPath = $python
        $shortcut.Arguments = '-m guide2achieve'
        $shortcut.WorkingDirectory = $HOME
        $shortcut.IconLocation = Join-Path $folder 'Lib\site-packages\guide2achieve\assets\app.ico'
        $shortcut.Description = 'Guide2Achieve'
        $shortcut.Save()

        if (-not $env:GUIDE2ACHIEVE_NO_START) { Start-Process $python '-m guide2achieve' -WorkingDirectory $HOME }
        Say 'Done! The trophy is next to the clock, behind the ^ arrow. Next time, open Guide2Achieve from the Start menu.' 'Pronto! O troféu fica perto do relógio, atrás da seta ^. Da próxima vez, abra o Guide2Achieve pelo menu Iniciar.' 'Green'
    } catch {
        Say "Could not finish: $($_.Exception.Message)" "Não foi possível terminar: $($_.Exception.Message)" 'Red'
        Say "You can run the same command again. Help: https://github.com/$repo/issues" "Você pode rodar o mesmo comando de novo. Ajuda: https://github.com/$repo/issues" 'Red'
    }
}
