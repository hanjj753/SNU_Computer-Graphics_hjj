param(
    [string]$SourceDeck = 'D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\candidate_raw.pptx',
    [string]$SaveDeck = 'D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\candidate_themed.pptx',
    [string]$RenderDirectory = 'D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\native_preview'
)
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class DemoDayFonts {
 [DllImport("gdi32.dll", CharSet=CharSet.Unicode)] public static extern int AddFontResourceEx(string path, uint flags, IntPtr reserved);
 [DllImport("gdi32.dll", CharSet=CharSet.Unicode)] public static extern bool RemoveFontResourceEx(string path, uint flags, IntPtr reserved);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern bool SendNotifyMessage(IntPtr hwnd, uint msg, UIntPtr wparam, IntPtr lparam);
}
'@
$fontPaths = @('D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\NanumGothic-Regular.ttf', 'D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\NanumGothic-Bold.ttf')
$pptApp = $null
$demoDeck = $null
try {
    foreach ($fontPath in $fontPaths) { Write-Output ('Font resources added: ' + [DemoDayFonts]::AddFontResourceEx($fontPath, 0, [IntPtr]::Zero)) }
    [DemoDayFonts]::SendNotifyMessage([IntPtr]65535, 0x001D, [UIntPtr]::Zero, [IntPtr]::Zero) | Out-Null
    $pptApp = New-Object -ComObject PowerPoint.Application
    $pptApp.DisplayAlerts = 1
    $demoDeck = $pptApp.Presentations.Open($SourceDeck, 0, 0, 0)
    # The authoring deck already inherits the imported THMX theme.
    # Reapplying it here would remove the authored shared layout artwork.
    $demoDeck.SaveAs($SaveDeck, 24, -1)
    New-Item -ItemType Directory -Path $RenderDirectory -Force | Out-Null
    for ($slideIndex = 1; $slideIndex -le $demoDeck.Slides.Count; $slideIndex++) {
        $demoDeck.Slides.Item($slideIndex).Export((Join-Path $RenderDirectory ('slide-' + $slideIndex.ToString('00') + '.png')), 'PNG', 1280, 720)
    }
    $demoDeck.SaveAs((Join-Path $RenderDirectory 'preview.pdf'), 32)
    Write-Output ('Saved ' + $SaveDeck + '; slides ' + $demoDeck.Slides.Count)
} finally {
    if ($null -ne $demoDeck) { $demoDeck.Close(); [Runtime.InteropServices.Marshal]::ReleaseComObject($demoDeck) | Out-Null }
    if ($null -ne $pptApp) { $pptApp.Quit(); [Runtime.InteropServices.Marshal]::ReleaseComObject($pptApp) | Out-Null }
    foreach ($fontPath in $fontPaths) { [DemoDayFonts]::RemoveFontResourceEx($fontPath, 0, [IntPtr]::Zero) | Out-Null }
    [DemoDayFonts]::SendNotifyMessage([IntPtr]65535, 0x001D, [UIntPtr]::Zero, [IntPtr]::Zero) | Out-Null
}
