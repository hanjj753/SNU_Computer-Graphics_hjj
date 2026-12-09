$pptApp = $null
$themeDeck = $null
try {
    $pptApp = New-Object -ComObject PowerPoint.Application
    $pptApp.DisplayAlerts = 1
    $themeDeck = $pptApp.Presentations.Add(0)
    $themeDeck.PageSetup.SlideWidth = 960
    $themeDeck.PageSetup.SlideHeight = 540
    $themeDeck.ApplyTheme('D:\Workspace\Computer Graphics\HW5\ppt\Purple Theme.thmx')
    $layouts = $themeDeck.Designs.Item(1).SlideMaster.CustomLayouts
    for ($layoutIndex = 1; $layoutIndex -le $layouts.Count; $layoutIndex++) {
        $sampleSlide = $themeDeck.Slides.AddSlide($themeDeck.Slides.Count + 1, $layouts.Item($layoutIndex))
        Write-Output ('Layout ' + $layoutIndex + ': ' + $layouts.Item($layoutIndex).Name)
        foreach ($shape in $sampleSlide.Shapes) {
            if ($shape.HasTextFrame -and $shape.Type -eq 14) {
                if ($shape.PlaceholderFormat.Type -eq 1 -or $shape.PlaceholderFormat.Type -eq 3) { $shape.TextFrame.TextRange.Text = 'Cornell Box' }
                else { $shape.TextFrame.TextRange.Text = 'HW4 and HW5 Demo Day' }
            }
        }
        $sampleSlide.Export(('D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\theme_layout_' + $layoutIndex + '.png'), 'PNG', 1280, 720)
    }
    $themeDeck.SaveAs('D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_build_20261209\theme_seed.pptx', 24)
    Write-Output ('Slides ' + $themeDeck.Slides.Count)
} finally {
    if ($null -ne $themeDeck) { $themeDeck.Close(); [Runtime.InteropServices.Marshal]::ReleaseComObject($themeDeck) | Out-Null }
    if ($null -ne $pptApp) { $pptApp.Quit(); [Runtime.InteropServices.Marshal]::ReleaseComObject($pptApp) | Out-Null }
}
