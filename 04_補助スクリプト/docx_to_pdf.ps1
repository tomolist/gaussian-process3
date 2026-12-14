# docx を Word で PDF に書き出す。使い方（リポジトリ直下で）：pwsh -NoProfile -File 04_補助スクリプト/docx_to_pdf.ps1 <docx> <pdf>
# 同じ名前の PDF があれば、上書きせずに止まる。最後に、ページ数と字数を表示する。
param([Parameter(Mandatory)][string]$Docx, [Parameter(Mandatory)][string]$Pdf)
$ErrorActionPreference = 'Stop'
$src = (Resolve-Path -LiteralPath $Docx).Path
$dst = [System.IO.Path]::GetFullPath($Pdf, (Get-Location).Path)
if (Test-Path -LiteralPath $dst) { throw "同じ名前の PDF がある：$dst" }
$word = New-Object -ComObject Word.Application
try {
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $doc = $word.Documents.Open($src, $false, $true)          # 読み取り専用で開く
    $doc.ExportAsFixedFormat($dst, 17)                        # 17 = PDF
    Write-Output "PDF：$dst（$($doc.ComputeStatistics(2)) ページ、$($doc.ComputeStatistics(1)) 行）"
    $doc.Close($false)
}
finally {
    $word.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
