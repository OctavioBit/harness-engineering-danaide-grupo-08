# Prueba R6/R8: entorno Compose nuevo, creación, reinicio y persistencia del volumen.
$ErrorActionPreference = "Stop"
$composeFile = Join-Path $PSScriptRoot "../compose.yaml"
$projectName = "mda-smoke-" + [guid]::NewGuid().ToString("N")
$composeArgs = @("compose", "--project-name", $projectName, "--file", $composeFile)
$savedVariables = @{}
$testVariables = @{
    POSTGRES_PASSWORD = [guid]::NewGuid().ToString("N")
    POSTGRES_USER = "mda_smoke"
    POSTGRES_DB = "mda_smoke"
    API_PORT = "0"
}

function Invoke-Compose {
    & docker @composeArgs @args
    if ($LASTEXITCODE -ne 0) { throw "Falló Docker Compose: $args" }
}

function Get-ApiUrl {
    $binding = Invoke-Compose port api 8000
    return "http://$($binding.Trim())"
}

try {
    foreach ($key in $testVariables.Keys) {
        $savedVariables[$key] = [Environment]::GetEnvironmentVariable($key, "Process")
        [Environment]::SetEnvironmentVariable($key, $testVariables[$key], "Process")
    }
    Invoke-Compose up --build --detach --wait --wait-timeout 120 api
    $baseUrl = Get-ApiUrl
    $initial = Invoke-RestMethod "$baseUrl/tickets"
    if ($initial.total -ne 0) { throw "El entorno nuevo debe estar vacío" }
    $payload = @{
        categoria = "Soporte"
        prioridad = "alta"
        descripcion = "Ticket sintético para verificar persistencia de Compose"
    } | ConvertTo-Json
    $ticket = Invoke-RestMethod "$baseUrl/tickets" -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($payload))
    if (-not $ticket.id) { throw "La creación no devolvió un identificador" }
    Invoke-Compose stop api db
    Invoke-Compose up --detach --wait --wait-timeout 120 api
    $baseUrl = Get-ApiUrl
    $recovered = Invoke-RestMethod "$baseUrl/tickets/$($ticket.id)"
    if ($recovered.id -ne $ticket.id -or $recovered.descripcion -ne $ticket.descripcion) {
        throw "El ticket no se conservó después del reinicio"
    }
    $listed = Invoke-RestMethod "$baseUrl/tickets"
    if ($listed.total -ne 1 -or @($listed.items).Count -ne 1) {
        throw "El listado no coincide con el ticket persistido"
    }
    Write-Output "R6/R8 OK: arranque limpio y ticket conservado después de reiniciar API y PostgreSQL."
}
finally {
    try {
        # Solo elimina recursos del proyecto de prueba creado por este script.
        Invoke-Compose down --volumes --remove-orphans
    }
    finally {
        foreach ($key in $savedVariables.Keys) {
            [Environment]::SetEnvironmentVariable($key, $savedVariables[$key], "Process")
        }
    }
}
