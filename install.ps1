# Red List Girls. -Andean Flamingo- 简体中文补丁 安装 / 还原
# 只用 Windows 自带的 PowerShell。读取玩家自己的原版文件，把 payload\ 里的两块数据替换进去。
param(
    [switch]$Restore,
    [string]$GameDir
)
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackupName = '_zh_backup'
$Targets = @(
    @{ Name = 'data06000.arc'; Entry = 'sc._bsi';         Payload = 'sc._bsi.dsc';
       Orig = '3E96DACF7585FA7A96BFE3022ED6A9ED4E504C8E28256B352CEB4B0FEF84FF7E' },
    @{ Name = 'data01100.arc'; Entry = '_languageselect'; Payload = '_languageselect.dsc';
       Orig = 'BA3C5F89CCB11CB07BDC39B2F2854A436A9C86E5F7156880FC8F03847656AC15' }
)

function Get-BytesSha256([byte[]]$Bytes) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return (($sha.ComputeHash($Bytes) | ForEach-Object { $_.ToString('X2') }) -join '') }
    finally { $sha.Dispose() }
}

function Get-FileSha256([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return '' }
    return Get-BytesSha256 ([System.IO.File]::ReadAllBytes($Path))
}

function Find-Game {
    $cands = @()
    if ($GameDir) { $cands += $GameDir }
    else { $cands += (Split-Path -Parent $Here); $cands += $Here; $cands += (Get-Location).Path }
    foreach ($c in $cands) {
        if ($c -and (Test-Path -LiteralPath (Join-Path $c 'redlistgirls1.exe') -PathType Leaf)) {
            return (Resolve-Path -LiteralPath $c).ProviderPath
        }
    }
    throw '找不到游戏目录。请把补丁文件夹整个放进游戏目录（和 redlistgirls1.exe 同一层）再运行。'
}

function Build-Arc([byte[]]$Src, [string]$Entry, [byte[]]$Payload) {
    if ([System.Text.Encoding]::ASCII.GetString($Src, 0, 12) -ne 'BURIKO ARC20') { throw '文件格式不对（不是 BURIKO ARC20）。' }
    $n = [int][BitConverter]::ToUInt32($Src, 12)
    $base = 16 + $n * 128
    $ms = New-Object System.IO.MemoryStream
    $ms.Write($Src, 0, 16)
    $chunks = New-Object System.Collections.ArrayList
    $off = 0
    $found = $false
    for ($i = 0; $i -lt $n; $i++) {
        $hdr = New-Object byte[] 128
        [Array]::Copy($Src, 16 + $i * 128, $hdr, 0, 128)
        $len = 0
        while ($len -lt 96 -and $hdr[$len] -ne 0) { $len++ }
        $name = [System.Text.Encoding]::ASCII.GetString($hdr, 0, $len)
        $eoff = [int][BitConverter]::ToUInt32($hdr, 96)
        $esize = [int][BitConverter]::ToUInt32($hdr, 100)
        if ($name -ceq $Entry) {
            $data = $Payload
            $found = $true
        } else {
            $data = New-Object byte[] $esize
            [Array]::Copy($Src, $base + $eoff, $data, 0, $esize)
        }
        [Array]::Copy([BitConverter]::GetBytes([uint32]$off), 0, $hdr, 96, 4)
        [Array]::Copy([BitConverter]::GetBytes([uint32]$data.Length), 0, $hdr, 100, 4)
        $ms.Write($hdr, 0, 128)
        [void]$chunks.Add($data)
        $off += $data.Length
    }
    if (-not $found) { throw "在原版文件里没找到 $Entry。" }
    foreach ($d in $chunks) { $ms.Write($d, 0, $d.Length) }
    return ,$ms.ToArray()
}

function Read-Expected {
    $map = @{}
    $p = Join-Path $Here 'payload\expected.txt'
    if (Test-Path -LiteralPath $p) {
        foreach ($line in [System.IO.File]::ReadAllLines($p)) {
            $parts = $line.Trim() -split '\s+'
            if ($parts.Count -eq 2) { $map[$parts[0]] = $parts[1].ToUpperInvariant() }
        }
    }
    return $map
}

function Install-Patch([string]$Game) {
    $bdir = Join-Path $Game $BackupName
    $expected = Read-Expected
    $plan = @()
    foreach ($t in $Targets) {
        $gp = Join-Path $Game $t.Name
        $bp = Join-Path $bdir $t.Name
        if ((Get-FileSha256 $bp) -eq $t.Orig) { $src = $bp }
        elseif ((Get-FileSha256 $gp) -eq $t.Orig) { $src = $gp }
        else {
            throw ("$($t.Name) 和本补丁对应的原版（Steam 版 Ver 1.00）不一致，也没有找到原版备份。`n" +
                   '可能是游戏更新过。请先在 Steam 里「验证游戏文件的完整性」恢复原版，再安装。')
        }
        $payloadPath = Join-Path $Here ('payload\' + $t.Payload)
        if (-not (Test-Path -LiteralPath $payloadPath -PathType Leaf)) { throw "补丁文件缺失：payload\$($t.Payload)" }
        $out = Build-Arc ([System.IO.File]::ReadAllBytes($src)) $t.Entry ([System.IO.File]::ReadAllBytes($payloadPath))
        $want = $expected[$t.Name]
        if ($want -and ((Get-BytesSha256 $out) -ne $want)) { throw "生成的 $($t.Name) 校验不通过，已停止，游戏文件没有改动。" }
        $plan += ,@($t, $src, $gp, $bp, $out)
    }
    if (-not (Test-Path -LiteralPath $bdir)) { New-Item -ItemType Directory -Path $bdir | Out-Null }
    foreach ($p in $plan) {
        $t, $src, $gp, $bp, $out = $p
        if ($src -ne $bp) { Copy-Item -LiteralPath $src -Destination $bp -Force }
    }
    foreach ($p in $plan) {
        $t, $src, $gp, $bp, $out = $p
        [System.IO.File]::WriteAllBytes($gp, $out)
    }
    Write-Host ''
    Write-Host '安装完成。启动游戏，开新游戏时在语言提示里选「更改语言」→「简体中文」。' -ForegroundColor Green
    Write-Host "原版文件备份在：$bdir"
}

function Restore-Original([string]$Game) {
    $bdir = Join-Path $Game $BackupName
    foreach ($t in $Targets) {
        $bp = Join-Path $bdir $t.Name
        if ((Get-FileSha256 $bp) -ne $t.Orig) {
            throw "没有找到可用的原版备份 $bp。可以在 Steam 里「验证游戏文件的完整性」恢复原版。"
        }
    }
    foreach ($t in $Targets) {
        Copy-Item -LiteralPath (Join-Path $bdir $t.Name) -Destination (Join-Path $Game $t.Name) -Force
    }
    Write-Host ''
    Write-Host '已还原为原版文件。' -ForegroundColor Green
}

try {
    $game = Find-Game
    Write-Host "游戏目录：$game"
    if ($Restore) { Restore-Original $game } else { Install-Patch $game }
    exit 0
} catch [System.IO.IOException] {
    Write-Host ''
    Write-Host ('写入失败：' + $_.Exception.Message) -ForegroundColor Red
    Write-Host '如果游戏正在运行，请先关闭游戏再试。' -ForegroundColor Red
    exit 1
} catch {
    Write-Host ''
    Write-Host ('出错了：' + $_.Exception.Message) -ForegroundColor Red
    exit 1
}
