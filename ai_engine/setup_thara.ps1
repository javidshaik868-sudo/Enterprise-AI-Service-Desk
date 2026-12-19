$ErrorActionPreference = "Stop"

$ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollamaCommand) {
    throw "Ollama is required. Install Ollama for Windows, then run this script again."
}

$baseUrl = "http://127.0.0.1:11434"
$healthUrl = "$baseUrl/api/tags"
$modelFile = Join-Path $PSScriptRoot "Modelfile"

if (-not (Test-Path -LiteralPath $modelFile)) {
    throw "Thara Modelfile not found: $modelFile"
}

try {
    $null = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2
} catch {
    Write-Output "Starting the local Ollama service..."
    Start-Process -FilePath $ollamaCommand.Source -ArgumentList "serve" -WindowStyle Hidden

    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Seconds 1
        try {
            $null = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2
            $ready = $true
            break
        } catch {
        }
    }

    if (-not $ready) {
        throw "Ollama did not start at $baseUrl. Open Ollama and try again."
    }
}

Write-Output "Downloading the Qwen 2.5 1.5B base model (first run only)..."
& $ollamaCommand.Source pull "qwen2.5:1.5b"
if ($LASTEXITCODE -ne 0) {
    throw "Could not download qwen2.5:1.5b. Check your internet connection and retry."
}

Write-Output "Creating your customized local model, Thara..."
& $ollamaCommand.Source create "thara" -f $modelFile
if ($LASTEXITCODE -ne 0) {
    throw "Ollama could not create Thara from $modelFile."
}

Write-Output "Thara is ready. Start the dashboard with:"
Write-Output 'py -3.11 -m streamlit run "frontend\app.py"'
