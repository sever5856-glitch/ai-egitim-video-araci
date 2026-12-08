param(
    [Parameter(Mandatory=$true)][string]$TextFile,
    [Parameter(Mandatory=$true)][string]$OutputFile,
    [string]$Voice = ''
)
$ErrorActionPreference = 'Stop'
$text = Get-Content -LiteralPath $TextFile -Raw -Encoding UTF8
if ([string]::IsNullOrWhiteSpace($text)) { throw 'Metin dosyası boş.' }
$voiceEngine = New-Object -ComObject SAPI.SpVoice
if ($Voice) {
    $token = $voiceEngine.GetVoices() | Where-Object { $_.Id -eq $Voice -or $_.GetDescription() -eq $Voice } | Select-Object -First 1
    if (-not $token) { throw "SAPI sesi bulunamadı: $Voice" }
    $voiceEngine.Voice = $token
}
$stream = New-Object -ComObject SAPI.SpFileStream
$stream.Open($OutputFile, 3, $false)
$voiceEngine.AudioOutputStream = $stream
[void]$voiceEngine.Speak($text)
$stream.Close()
