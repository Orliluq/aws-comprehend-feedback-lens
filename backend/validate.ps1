#!/usr/bin/env pwsh
# Script de validación del template SAM

Write-Host "🔍 Validando template.yaml..." -ForegroundColor Cyan

# Validar con SAM CLI
Write-Host "`n1️⃣ Validación con SAM CLI..." -ForegroundColor Yellow
sam validate --lint

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Template válido!" -ForegroundColor Green
} else {
    Write-Host "❌ Errores encontrados en el template" -ForegroundColor Red
    exit 1
}

# Construir con SAM
Write-Host "`n2️⃣ Construyendo con SAM..." -ForegroundColor Yellow
sam build

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Build exitoso!" -ForegroundColor Green
} else {
    Write-Host "❌ Errores en el build" -ForegroundColor Red
    exit 1
}

Write-Host "`n✨ Validación completa exitosa!" -ForegroundColor Green
