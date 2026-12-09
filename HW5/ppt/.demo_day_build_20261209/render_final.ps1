$pptApp = $null
$demoDeck = $null
$finalSource = 'D:\Workspace\Computer Graphics\HW5\ppt\HW4_HW5_Demo_Day_초안1.pptx'
$finalRenderDirectory = 'D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\final_preview'
try {
    New-Item -ItemType Directory -Path $finalRenderDirectory -Force | Out-Null
    $pptApp = New-Object -ComObject PowerPoint.Application
    $pptApp.DisplayAlerts = 1
    $demoDeck = $pptApp.Presentations.Open($finalSource, -1, 0, 0)
    $nativeChartCount = 0
    for ($slideIndex = 1; $slideIndex -le $demoDeck.Slides.Count; $slideIndex++) {
        $nativeSlide = $demoDeck.Slides.Item($slideIndex)
        $nativeSlide.Export((Join-Path $finalRenderDirectory ('slide-' + $slideIndex.ToString('00') + '.png')), 'PNG', 1280, 720)
        foreach ($nativeShape in $nativeSlide.Shapes) {
            if ($nativeShape.HasChart -eq -1) {
                $nativeChartCount++
                Write-Output ('Native chart slide ' + $slideIndex + ': ' + (($nativeShape.Chart.SeriesCollection(1).Values) -join ', '))
            }
        }
    }
    $demoDeck.SaveAs((Join-Path $finalRenderDirectory 'preview.pdf'), 32)
    Write-Output ('Rendered ' + $demoDeck.Slides.Count + ' slides; native charts ' + $nativeChartCount)
} finally {
    if ($null -ne $demoDeck) { $demoDeck.Close(); [Runtime.InteropServices.Marshal]::ReleaseComObject($demoDeck) | Out-Null }
    if ($null -ne $pptApp) { $pptApp.Quit(); [Runtime.InteropServices.Marshal]::ReleaseComObject($pptApp) | Out-Null }
}
