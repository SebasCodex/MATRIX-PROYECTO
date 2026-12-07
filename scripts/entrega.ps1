$ErrorActionPreference = "Stop"

$fecha = Get-Date -Format "yyyy-MM-dd"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $raiz

$bundle = Join-Path $raiz "matrix_$fecha.bundle"
$temporal = Join-Path ([System.IO.Path]::GetTempPath()) ("matrix-entrega-" + [Guid]::NewGuid().ToString("N"))
$clon = Join-Path $temporal "clon"

Write-Host "1. Crear bundle desde main"
& git rev-parse --verify main
if ($LASTEXITCODE -ne 0) { throw "La rama main no existe." }
& git bundle create $bundle main
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el bundle." }

Write-Host "2. Verificar bundle"
& git bundle verify $bundle
if ($LASTEXITCODE -ne 0) { throw "git bundle verify encontró errores." }

Write-Host "3. Crear clon limpio desde el bundle"
New-Item -ItemType Directory -Path $temporal -Force | Out-Null
& git clone --branch main $bundle $clon
if ($LASTEXITCODE -ne 0) { throw "No se pudo clonar el bundle." }
Set-Location $clon

Write-Host "4. Instalar dependencias en un entorno virtual"
& python -m venv .venv
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno virtual." }
$python = Join-Path $clon ".venv\Scripts\python.exe"
& $python -m pip install --disable-pip-version-check -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Falló la instalación de dependencias." }

Write-Host "5. Ejecutar pruebas en el clon"
& $python -m unittest discover -s pruebas -v
if ($LASTEXITCODE -ne 0) { throw "La suite falló en el clon limpio." }

Write-Host "6. Auditar archivos versionados"
$archivos = @(& git ls-files)
$prohibidos = @($archivos | Where-Object {
    $_ -match '^(raw|limpio|fuentes|datos_privados)/' -or
    $_ -match '(^|/)tabla_codigos\.csv$' -or
    $_ -match '(^|/)\.env($|/)' -or
    $_ -match '\.xlsx?$'
})
$csvPermitidos = @(
    "metricas/lotes.csv",
    "pruebas/banco_preguntas.csv",
    "pruebas/respuestas_modelo_plantilla.csv",
    "docs/calidad-datos-706.csv"
)
$csvInseguros = @($archivos | Where-Object {
    $_ -match '\.csv$' -and $_ -notin $csvPermitidos
})
if ($prohibidos.Count -gt 0 -or $csvInseguros.Count -gt 0) {
    throw "La auditoría de privacidad encontró archivos prohibidos."
}
Write-Host "git ls-files: 0 rutas privadas y 0 CSV no permitidos"

Write-Host "7. Verificar tamaño del bundle"
$tamano = (Get-Item $bundle).Length
if ($tamano -ge 5MB) { throw "El bundle supera o iguala 5 MB." }
Write-Host ("Tamaño bundle: {0:N0} bytes" -f $tamano)

Write-Host "8. Comparar hash del informe con HEAD"
$head = (& git rev-parse HEAD).Trim()
$plantilla = Join-Path $clon "docs\entregas\AAAA-MM-DD.md"
if (-not (Test-Path $plantilla)) {
    $plantillaFuente = Join-Path $raiz "docs\entregas\AAAA-MM-DD.md"
    if (-not (Test-Path $plantillaFuente)) { throw "Falta la plantilla de informe en el repositorio." }
    Copy-Item $plantillaFuente $plantilla -Force
}
$informe = Get-Content $plantilla -Raw
if (-not $informe.Contains("PENDIENTE")) {
    if (-not $informe.Contains($head)) { throw "El informe no contiene el hash HEAD." }
} else {
    $informe = $informe.Replace(
        'Hash del último commit: `PENDIENTE`',
        ('Hash del último commit: `' + $head + '`')
    )
    Set-Content -Path $plantilla -Value $informe -Encoding UTF8
    $informe = Get-Content $plantilla -Raw
    if (-not $informe.Contains($head)) { throw "No se pudo registrar el hash HEAD en el informe." }
}
Write-Host "Hash del último commit: $head"

Set-Location $raiz
Write-Host "Entrega completada correctamente."
