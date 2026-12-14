param([string]$Deck, [string]$OutDir, [string]$Pdf = "")
# Render every slide of a .pptx to PNG through WPS Presentation (ProgID KWPP.Application),
# and optionally save the deck as PDF (32 = ppSaveAsPDF). This is how the user sees the deck:
# the PC has WPS, not PowerPoint.
#   powershell -File tools/slides/render_wps.ps1 -Deck <abs .pptx> -OutDir <abs dir> [-Pdf <abs .pdf>]
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Get-ChildItem $OutDir -Filter "slide-*.png" | Remove-Item -Force
$app = New-Object -ComObject KWPP.Application
try {
    $pres = $app.Presentations.Open($Deck, -1, 0, 0)
    for ($i = 1; $i -le $pres.Slides.Count; $i++) {
        $png = Join-Path $OutDir ("slide-{0}.png" -f $i)
        $pres.Slides.Item($i).Export($png, "PNG", 1600, 900)
        Write-Output $png
    }
    if ($Pdf) {
        $pres.SaveAs($Pdf, 32)
        Write-Output $Pdf
    }
    $pres.Close()
} finally {
    try { $app.Quit() } catch {}
}
