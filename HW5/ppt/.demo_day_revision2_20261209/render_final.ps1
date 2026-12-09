$pptApp=$null
$demoDeck=$null
$finalSource='D:\Workspace\Computer Graphics\HW5\ppt\HW4_HW5_Demo_Day_초안2.pptx'
$finalRenderDirectory='D:\Workspace\Computer Graphics\HW5\ppt\.demo_day_revision2_20261209\final_preview'
$before=(Get-FileHash -LiteralPath $finalSource -Algorithm SHA256).Hash
try {
    New-Item -ItemType Directory -Path $finalRenderDirectory -Force | Out-Null
    $pptApp=New-Object -ComObject PowerPoint.Application
    $pptApp.DisplayAlerts=1
    $demoDeck=$pptApp.Presentations.Open($finalSource,-1,0,0)
    $chartCount=0
    $overflow=@()
    for($i=1;$i -le $demoDeck.Slides.Count;$i++) {
        $slide=$demoDeck.Slides.Item($i)
        $slide.Export((Join-Path $finalRenderDirectory ('slide-'+$i.ToString('00')+'.png')),'PNG',1280,720)
        foreach($s in $slide.Shapes) {
            if($s.HasChart -eq -1) {
                $chartCount++
                Write-Output ('Native chart slide '+$i+': '+(($s.Chart.SeriesCollection(1).Values)-join ', '))
            }
            if($s.HasTextFrame -eq -1 -and $s.TextFrame2.HasText -eq -1) {
                $t=$s.TextFrame2.TextRange
                if(($t.BoundHeight -gt $s.Height+3) -or ($t.BoundWidth -gt $s.Width+3)) {
                    $overflow += [pscustomobject]@{slide=$i;name=$s.Name;text=$t.Text;shapeHeight=$s.Height;boundHeight=$t.BoundHeight;shapeWidth=$s.Width;boundWidth=$t.BoundWidth}
                }
            }
        }
    }
    $demoDeck.SaveAs((Join-Path $finalRenderDirectory 'preview.pdf'),32)
    ConvertTo-Json -InputObject $overflow -Depth 5 | Set-Content -LiteralPath (Join-Path $finalRenderDirectory 'text_overflow.json') -Encoding utf8
    Write-Output ('Rendered '+$demoDeck.Slides.Count+' slides; native charts '+$chartCount+'; possible text overflow '+$overflow.Count)
} finally {
    if($null -ne $demoDeck){$demoDeck.Close();[Runtime.InteropServices.Marshal]::ReleaseComObject($demoDeck)|Out-Null}
    if($null -ne $pptApp){$pptApp.Quit();[Runtime.InteropServices.Marshal]::ReleaseComObject($pptApp)|Out-Null}
}
$after=(Get-FileHash -LiteralPath $finalSource -Algorithm SHA256).Hash
if($before -ne $after){throw 'Read-only verification changed the PPTX'}
Write-Output ('Verified unchanged SHA256 '+$after)
