# Roda um .cmd em uma janela real do Prompt de Comando e captura somente ela.
# uso: print_terminal.ps1 -Etapa etapa.cmd -Saida print.png [-Linhas 45] [-Limite 300]
param(
    [Parameter(Mandatory)][string]$Etapa,
    [Parameter(Mandatory)][string]$Saida,
    [int]$Linhas = 45,
    [int]$Colunas = 150,
    [int]$Limite = 300
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Janela {
    public struct RECT { public int L, T, R, B; }
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindow(string c, string t);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
}
'@
[void][Janela]::SetProcessDPIAware()

$Etapa = (Resolve-Path -LiteralPath $Etapa).Path
$projeto = Split-Path -Parent $PSScriptRoot
$titulo = 'Calango-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
$fim = Join-Path $env:TEMP "$titulo.fim"
$lancador = Join-Path $env:TEMP "$titulo.cmd"
# O title fica por último: só depois dele a janela pode ser encontrada.
@"
@echo off
chcp 65001 >nul
mode con cols=$Colunas lines=$Linhas
title $titulo
prompt `$G`$S
cls
echo on
@call "$Etapa"
@echo ok> "$fim"
@title $titulo
@pause >nul
"@ | Set-Content -LiteralPath $lancador -Encoding ascii

Start-Process conhost.exe -ArgumentList "cmd.exe /d /c `"$lancador`"" -WorkingDirectory $projeto
$h = [IntPtr]::Zero
try {
    $prazo = (Get-Date).AddSeconds($Limite)
    while (-not (Test-Path -LiteralPath $fim)) {
        if ((Get-Date) -gt $prazo) { throw "Tempo esgotado em $Etapa" }
        Start-Sleep -Milliseconds 500
    }
    Start-Sleep -Seconds 1
    $h = [Janela]::FindWindow([NullString]::Value, $titulo)
    if ($h -eq [IntPtr]::Zero) { throw 'Janela nao encontrada' }
    $r = New-Object Janela+RECT
    [void][Janela]::GetWindowRect($h, [ref]$r)
    $bmp = New-Object System.Drawing.Bitmap ($r.R - $r.L), ($r.B - $r.T)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $dc = $g.GetHdc()
    $ok = [Janela]::PrintWindow($h, $dc, 2)
    $g.ReleaseHdc($dc); $g.Dispose()
    if (-not $ok) { throw 'PrintWindow falhou' }
    $destino = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Saida)
    $bmp.Save($destino, [System.Drawing.Imaging.ImageFormat]::Png)
    "salvo: $Saida ($($bmp.Width)x$($bmp.Height))"
    $bmp.Dispose()
}
finally {
    if ($h -ne [IntPtr]::Zero) { [void][Janela]::PostMessage($h, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero) }
    Remove-Item -LiteralPath $fim, $lancador -Force -ErrorAction SilentlyContinue
}
