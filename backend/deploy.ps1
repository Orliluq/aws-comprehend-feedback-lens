#!/usr/bin/env pwsh
# Script de despliegue para Feedback Lens

Write-Host "🚀 Desplegando Feedback Lens..." -ForegroundColor Cyan

# 1. Validar template
Write-Host "`n1️⃣ Validando template..." -ForegroundColor Yellow
sam validate --lint

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error en la validación del template" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Template válido" -ForegroundColor Green

# 2. Build
Write-Host "`n2️⃣ Construyendo aplicación..." -ForegroundColor Yellow
sam build

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error en el build" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Build exitoso" -ForegroundColor Green

# 3. Deploy
Write-Host "`n3️⃣ Desplegando a AWS..." -ForegroundColor Yellow
sam deploy

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error en el despliegue" -ForegroundColor Red
    exit 1
}

Write-Host "`n✨ Despliegue completado exitosamente!" -ForegroundColor Green

# 4. Mostrar outputs
Write-Host "`n4️⃣ Outputs del stack:" -ForegroundColor Yellow
aws cloudformation describe-stacks --stack-name feedback-lens --query "Stacks[0].Outputs" --output table

Write-Host "`n🎉 ¡Listo! Tu aplicación está desplegada." -ForegroundColor Green
