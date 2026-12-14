# Compila la versión portable de un solo archivo: dist\Pape_POS.exe
$ErrorActionPreference = "Stop"

Write-Host "Compilando Pape_POS.exe (versión portable)..." -ForegroundColor Cyan
if (Test-Path "dist\Pape_POS") { Remove-Item "dist\Pape_POS" -Recurse -Force }
if (Test-Path "dist\Pape_POS.exe") { Remove-Item "dist\Pape_POS.exe" -Force }
if (Test-Path "build") { Remove-Item "build" -Recurse -Force }

.\.venv\Scripts\pyinstaller.exe --clean --noconfirm Pape_POS.spec

if (Test-Path "dist\Pape_POS.exe") {
    $sizeMB = [math]::Round((Get-Item "dist\Pape_POS.exe").Length / 1MB, 2)
    Write-Host "Listo: dist\Pape_POS.exe ($sizeMB MB)" -ForegroundColor Green
    Write-Host "Solo copia Pape_POS.exe a cualquier carpeta y ejecútalo; creará pape.db, logs/ y tickets/ automáticamente."
} else {
    throw "No se encontró dist\Pape_POS.exe tras la compilación."
}
