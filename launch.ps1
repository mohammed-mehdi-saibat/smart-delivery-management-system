param([switch]$Test)

$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$port = 8001
$api = "http://127.0.0.1:$port"

function Wait-SdmsEndpoint {
    param([string]$Url, [scriptblock]$Ready, [int]$Seconds)

    $timer = [Diagnostics.Stopwatch]::StartNew()
    do {
        try {
            $result = Invoke-RestMethod -Uri $Url -TimeoutSec 3 -MaximumRedirection 0
            if (& $Ready $result) { return $true }
        }
        catch {
            Write-Verbose $_.Exception.Message
        }
        Start-Sleep -Seconds 1
    } while ($timer.Elapsed.TotalSeconds -lt $Seconds)
    return $false
}

function Initialize-SdmsRelay {
    $container = 'relay-desk-inference-1'
    try {
        $running = docker container ls --filter "name=^/$container$" --format '{{.Names}}'
        if ($running -ne $container) {
            Write-Host "Démarrage de $container..."
            docker start $container | Out-Null
            if ($LASTEXITCODE) { throw "Impossible de démarrer $container." }
        }
        $url = $settings.relay_desk_base_url.TrimEnd('/') + '/models'
        $model = $settings.relay_desk_model
        Write-Host "Vérification de Relay Desk ($model, délai maximal de 120 s)..."
        if (-not (Wait-SdmsEndpoint $url { param($r) $r.data.id -ccontains $model } 120)) {
            throw "Modèle $model indisponible."
        }
        Write-Host 'Chatbot prêt.'
    }
    catch {
        Write-Warning "$($_.Exception.Message) SDMS reste disponible sans chatbot."
    }
}

function Start-SdmsApi {
    $server = $null
    $ready = { param($r) $r.status -eq 'Healthy' }
    $listening = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    if ($port -in $listening.Port) {
        Write-Host "Port $port occupé, vérification de SDMS..."
    }
    else {
        Write-Host "Démarrage de SDMS sur $api. Ctrl+C pour arrêter le serveur."
        # La console partagée transmet Ctrl+C à Uvicorn pour son arrêt normal.
        $server = Start-Process -FilePath $python -NoNewWindow -PassThru -WorkingDirectory $PSScriptRoot -ArgumentList @(
            '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', $port
        )
    }
    if (-not (Wait-SdmsEndpoint "$api/health" $ready 15)) {
        throw "SDMS ne répond pas sur $port. Vérifiez le port et les journaux."
    }
    $schema = Invoke-RestMethod "$api/openapi.json" -TimeoutSec 5
    if ($schema.info.title -ne 'Smart Delivery Management System') {
        throw "Le port $port est utilisé par une autre application."
    }
    if (-not $server) { Write-Host 'Instance SDMS existante réutilisée.' }
    Write-Host "Swagger disponible sur $api/docs"
    try { Start-Process "$api/docs" }
    catch { Write-Warning 'Ouverture automatique impossible. Utilisez le lien ci-dessus.' }
    if ($server) {
        Wait-Process -InputObject $server
        if ($server.ExitCode) { throw "Arrêt de SDMS avec le code $($server.ExitCode)." }
    }
}

Push-Location -LiteralPath $PSScriptRoot
$previousTest = $env:SDMS_TEST_POSTGRES
$previousTemp = $env:PYTEST_DEBUG_TEMPROOT
try {
    Write-Host 'Vérification de Python, des dépendances et de la configuration...'
    if (-not (Test-Path $python -PathType Leaf)) { throw 'Environnement .venv absent. Suivez le README.' }
    if (-not (Test-Path .env -PathType Leaf)) { throw 'Créez .env à partir de .env.example et configurez PostgreSQL.' }
    $config = & $python -c @'
import sys
if sys.version_info[:2] != (3, 12):
    sys.exit('Python 3.12 requis.')
try:
    import alembic, psycopg, uvicorn
    from pydantic import ValidationError
    from app.main import app
    from app.core.config import Settings
except ImportError as exc:
    sys.exit(f'Module manquant ou incompatible : {exc.name}')
try:
    settings = Settings()
except ValidationError as exc:
    fields = ', '.join(str(error['loc'][0]).upper() for error in exc.errors())
    sys.exit(f'Configuration invalide : {fields}')
print(settings.model_dump_json(include={'relay_desk_base_url', 'relay_desk_model'}))
'@
    if ($LASTEXITCODE) { throw 'Vérifiez .env, Python 3.12 et les dépendances du README.' }
    $settings = $config | ConvertFrom-Json
    & $python -m pip check
    if ($LASTEXITCODE) { throw 'Dépendances incompatibles. Vérifiez requirements-dev.txt.' }

    Write-Host 'Vérification de Docker et de PostgreSQL...'
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker Desktop est requis.' }
    docker info --format '{{.ServerVersion}}' | Out-Null
    if ($LASTEXITCODE) { throw 'Démarrez Docker Desktop puis réessayez.' }
    docker compose up -d --no-recreate --wait --wait-timeout 60 db
    if ($LASTEXITCODE) { throw 'PostgreSQL indisponible. Vérifiez Docker Compose et .env.' }
    & $python -c @'
from sqlalchemy.exc import SQLAlchemyError
from app.db.session import get_engine
try:
    get_engine().connect().close()
except SQLAlchemyError:
    raise SystemExit(1)
'@
    if ($LASTEXITCODE) { throw 'Connexion PostgreSQL impossible. Vérifiez les paramètres de .env.' }

    if ($Test) {
        Write-Host 'Tests PostgreSQL sur des bases temporaires...'
        $env:SDMS_TEST_POSTGRES = '1'
        $env:PYTEST_DEBUG_TEMPROOT = Join-Path $env:TEMP 'sdms-tests'
        New-Item -ItemType Directory -Force $env:PYTEST_DEBUG_TEMPROOT | Out-Null
        & $python -m pytest -q --tb=short -p no:cacheprovider
        exit $LASTEXITCODE
    }

    Write-Host 'Application des migrations Alembic...'
    & $python -m alembic upgrade head
    if ($LASTEXITCODE) { throw 'Échec des migrations Alembic.' }
    Initialize-SdmsRelay
    Start-SdmsApi
    exit 0
}
catch {
    Write-Host "Erreur SDMS — $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
finally {
    $env:SDMS_TEST_POSTGRES = $previousTest
    $env:PYTEST_DEBUG_TEMPROOT = $previousTemp
    Pop-Location
}
