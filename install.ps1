Write-Host "Installing ClipForge dependencies..."

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

if (-not (Test-Path "config.json")) {
    Copy-Item "config.example.json" "config.json"
}

if (Test-Path "frontend\package.json") {
    Write-Host "Installing Next.js frontend dependencies..."
    Push-Location "frontend"
    npm install
    if (-not (Test-Path ".env.local")) {
        Copy-Item ".env.example" ".env.local"
    }
    Pop-Location
}

Write-Host "Install complete. Ensure FFmpeg is installed and available on PATH."
Write-Host "Run backend: .\.venv\Scripts\python.exe run_api.py"
Write-Host "Run frontend: cd frontend; npm run dev"
