<#
.SYNOPSIS
  Generate WAV speech fixtures for scripts/bench_latency.py with the built-in
  Windows speech synthesizer (no downloads or keys needed).
.DESCRIPTION
  Writes 16 kHz mono 16-bit WAVs plus a .txt sidecar holding the script. With
  TRANSCRIBER=mock the benchmark sends the sidecar as the transcript; with a
  real provider (wispr/openai) the audio is actually transcribed.
.PARAMETER OutDir
  Output directory (default: scripts/fixtures, which is gitignored).
#>
param([string]$OutDir = (Join-Path $PSScriptRoot "fixtures"))

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

# name, speaking rate (-10..10), text. A '|' marks a 900 ms pause.
$speeches = @(
  @("structured_steady", 0, "Today I will argue that we should make public transport free. | First, free fares cut traffic, because many people only drive when the bus feels expensive. According to a study of Tallinn, ridership rose by fourteen percent after fares were removed. | Second, it helps families on low incomes, who spend a larger share of their money on travel. | Some say the cost is too high, but cities already subsidise roads far more heavily. | In conclusion, free public transport makes cities cleaner, fairer and less congested."),
  @("rushed_fillers", 4, "Um, so, I think we should, like, ban smartphones in schools. Uh, because, you know, students are always on them and they get distracted, um, all the time. And, like, teachers can't really, uh, do anything about it. So, yeah, I mean, we should ban them. Basically that's it."),
  @("slow_pauses", -3, "My position is that we should adopt a four-day work week. | | Workers would be more productive. | | According to a trial in the United Kingdom, most companies kept the same output with fewer hours. | | It would also improve wellbeing. | | To conclude, we should adopt a four-day week."),
  @("long_debate_turn", 1, "I believe we should lower the voting age to sixteen. | First, sixteen year olds already work and pay taxes, so they deserve a say in how that money is spent. Research from Austria found that turnout among sixteen year olds was higher than among young adults. | Second, voting early builds a lifelong habit, because people who vote in their first election tend to keep voting. | My opponent says they are not mature enough, um, but we do not test the maturity of any other voter. | And finally, the decisions made today on climate and housing will shape their lives the most. | In conclusion, lowering the voting age to sixteen is fair, it strengthens democracy, and it gives young people a voice on the issues that matter to them.")
)

$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  foreach ($s in $speeches) {
    $name, $rate, $text = $s
    $wav = Join-Path $OutDir "$name.wav"
    $prompt = New-Object System.Speech.Synthesis.PromptBuilder
    $parts = $text -split "\|"
    for ($i = 0; $i -lt $parts.Count; $i++) {
      if ($parts[$i].Trim()) { $prompt.AppendText($parts[$i].Trim()) }
      if ($i -lt $parts.Count - 1) { $prompt.AppendBreak([TimeSpan]::FromMilliseconds(900)) }
    }
    $synth.Rate = $rate
    $synth.SetOutputToWaveFile($wav, $format)
    $synth.Speak($prompt)
    $synth.SetOutputToNull()
    [IO.File]::WriteAllText((Join-Path $OutDir "$name.txt"), (($text -replace "\s*\|\s*", " ").Trim()))
    $seconds = [Math]::Round(((Get-Item $wav).Length - 44) / 32000.0, 1)
    Write-Host ("{0,-20} {1,6} s" -f $name, $seconds)
  }
} finally {
  $synth.Dispose()
}
Write-Host "Fixtures written to $OutDir"
