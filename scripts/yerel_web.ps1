<#
.SYNOPSIS
  Canlı veritabanıyla yerel API'yi (8000), web ağ geçidini (8504) ve telefon
  ekleme sürecini tek komutla açar.

.DESCRIPTION
  Önce derlenmiş web arayüzünü ve sanal ortam Python'u doğrular; salt okunur
  fiyat_takip_api rolüyle yerel API'yi ve web ağ geçidini başlatır, sağlık
  uçları hazır olunca tarayıcıda http://127.0.0.1:8504 adresini açar. Ardından
  sitede eklenen telefonları arayan app.worker sürecini başlatır; bu süreç yalnız
  kuyrukta iş varken pazaryerlerine istek atar. Pencere kapatıldığında
  başlattığı süreçleri temizce durdurur.

  Başlatma:  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\yerel_web.ps1
  Kısayol:   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\yerel_web.ps1 -KisayolOlustur
#>
param(
    [switch]$NoOpen,
    [switch]$KisayolOlustur
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$OutputEncoding = [Console]::OutputEncoding
$root = Split-Path -Parent $PSScriptRoot

if ($KisayolOlustur) {
    if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
        Write-Host 'Masaüstü kısayolu yalnızca Windows üzerinde oluşturulabilir.'
        exit 1
    }
    $desktop = [Environment]::GetFolderPath('Desktop')
    if ([string]::IsNullOrWhiteSpace($desktop)) {
        Write-Host 'Masaüstü klasörü bulunamadı.'
        exit 1
    }
    $shortcutPath = Join-Path $desktop 'Fiyat Takip Sitesi.lnk'
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = 'powershell.exe'
    $shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    $shortcut.WorkingDirectory = $root
    $shortcut.Description = 'Akıllı Telefon İndirim Takip — Canlı Yerel Web Arayüzü (127.0.0.1:8504)'
    $shortcut.Save()
    Write-Host "Masaüstü kısayolu oluşturuldu: $shortcutPath"
    exit 0
}

$distDir = if ($env:WEB_DIST_DIR) { $env:WEB_DIST_DIR } else { Join-Path $root 'web\dist' }
$distIndex = Join-Path $distDir 'index.html'
if (-not (Test-Path -LiteralPath $distIndex)) {
    Write-Host "Derlenmiş web arayüzü bulunamadı (web/dist/index.html). Önce web klasöründe 'npm.cmd run build' çalıştırın."
    exit 1
}

$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host 'Sanal ortam Python bulunamadı (.venv\Scripts\python.exe).'
    exit 1
}

function Test-LocalHttpOk {
    param([string]$Url)
    try {
        $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 -MaximumRedirection 0
        return ($resp.StatusCode -eq 200)
    } catch {
        return $false
    }
}

function Test-LocalPortOpen {
    param([int]$Port)
    $client = $null
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $async = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        if (-not $async.AsyncWaitHandle.WaitOne(400, $false)) {
            return $false
        }
        $client.EndConnect($async)
        return $true
    } catch {
        return $false
    } finally {
        if ($client) {
            $client.Dispose()
        }
    }
}

$apiHealthUrl = 'http://127.0.0.1:8000/livez'
$webHealthUrl = 'http://127.0.0.1:8504/_web/health'
$webUrl = 'http://127.0.0.1:8504'

function Start-PhoneWorker {
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $python
    $info.Arguments = '-m app.worker --supervised'
    $info.WorkingDirectory = $root
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    # Bu boruya hiç yazılmaz. Pencere nasıl kapanırsa kapansın boru da kapanır;
    # worker bunu görüp süren işi kuyruğa döndürerek durur.
    $info.RedirectStandardInput = $true
    return [System.Diagnostics.Process]::Start($info)
}

$alreadyRunning = (Test-LocalHttpOk $apiHealthUrl) -and (Test-LocalHttpOk $webHealthUrl)

if (-not $alreadyRunning -and ((Test-LocalPortOpen 8000) -or (Test-LocalPortOpen 8504))) {
    Write-Host 'Port 8000 veya 8504 başka bir süreç tarafından kullanılıyor. Önce o süreci kapatın.'
    exit 1
}

if ([string]::IsNullOrWhiteSpace($env:API_DATABASE_URL)) {
    $env:API_DATABASE_URL = 'postgresql://fiyat_takip_api@localhost:5432/fiyat_takip'
}

$apiProc = $null
$webProc = $null
$workerProc = $null

try {
    if ($alreadyRunning) {
        Write-Host "Yerel web arayüzü zaten çalışıyor: $webUrl"
    } else {
        $apiProc = Start-Process -FilePath $python `
            -ArgumentList @('-m', 'uvicorn', 'app.api.main:create_app', '--factory', '--host', '127.0.0.1', '--port', '8000', '--workers', '1') `
            -WorkingDirectory $root -PassThru -WindowStyle Hidden
        $webProc = Start-Process -FilePath $python `
            -ArgumentList @('-m', 'uvicorn', 'app.web_gateway:create_gateway', '--factory', '--host', '127.0.0.1', '--port', '8504', '--workers', '1') `
            -WorkingDirectory $root -PassThru -WindowStyle Hidden

        $ready = $false
        $deadline = (Get-Date).AddSeconds(15)
        while ((Get-Date) -lt $deadline) {
            if ($apiProc.HasExited -or $webProc.HasExited) {
                break
            }
            if ((Test-LocalHttpOk $apiHealthUrl) -and (Test-LocalHttpOk $webHealthUrl)) {
                $ready = $true
                break
            }
            Start-Sleep -Milliseconds 500
        }

        if (-not $ready) {
            if ($apiProc.HasExited -or $webProc.HasExited) {
                Write-Host 'Yerel API veya web ağ geçidi başlatılamadı. PostgreSQL ve ortam ayarlarını kontrol edin.'
            } else {
                Write-Host 'Yerel API veya web ağ geçidi 15 saniye içinde hazır olmadı.'
            }
            exit 1
        }

        Write-Host "Uygulama hazır: $webUrl (canlı veritabanı)"
    }
    if (-not $NoOpen) {
        try {
            Start-Process -FilePath $webUrl
        } catch {
            Write-Warning "Tarayıcı açılamadı. Uygulamaya $webUrl adresinden ulaşabilirsiniz."
        }
    }

    $workerProc = Start-PhoneWorker
    # Başlayamayan worker birkaç saniyede çıkar; site onsuz da çalışır.
    if ($workerProc.WaitForExit(5000)) {
        if ($workerProc.ExitCode -eq 3) {
            Write-Host 'Telefon ekleme süreci zaten başka bir pencerede çalışıyor.'
        } else {
            Write-Host 'Telefon ekleme süreci başlatılamadı; site çalışır, eklenen telefonlar sırada bekler. Ayrıntı: data\logs\worker.log'
        }
        if ($alreadyRunning) {
            exit 0
        }
    } else {
        Write-Host 'Telefon ekleme süreci hazır (günlük: data\logs\worker.log).'
    }
    Write-Host "Kapatmak için bu pencerede Enter'a basın (veya pencereyi kapatın)..."
    [void](Read-Host)
} finally {
    foreach ($proc in @($webProc, $apiProc)) {
        if ($proc -and -not $proc.HasExited) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        }
    }
    if ($apiProc -or $webProc) {
        Write-Host 'Yerel API ve web ağ geçidi kapatıldı.'
    }
    if ($workerProc -and -not $workerProc.HasExited) {
        Write-Host 'Telefon ekleme süreci kapatılıyor (süren iş varsa 45 saniyeyi bulabilir)...'
        $workerProc.StandardInput.Close()
        if (-not $workerProc.WaitForExit(45000)) {
            & taskkill.exe /T /F /PID $workerProc.Id | Out-Null
        }
        Write-Host 'Telefon ekleme süreci kapatıldı.'
    }
}
