# Download the hash-locked Linux wheels and rebuild or restore only the Codex service.
[CmdletBinding(DefaultParameterSetName = 'Build')]
param(
    [Parameter(Mandatory = $true, ParameterSetName = 'DryRun')]
    [switch]$DryRun,

    [Parameter(Mandatory = $true, ParameterSetName = 'Revert')]
    [switch]$Revert,

    [Parameter(Mandatory = $true, ParameterSetName = 'DryRun')]
    [Parameter(ParameterSetName = 'Build')]
    [Parameter(ParameterSetName = 'Revert')]
    [string]$Root = (Join-Path $PSScriptRoot '..')
)

$ErrorActionPreference = 'Stop'
$localImage = 'arguswatch-codex:local'
$backupImage = 'arguswatch-codex:pre-checks'

Push-Location -LiteralPath $Root
try {
    if ($Revert) {
        docker image tag $backupImage $localImage
        if ($LASTEXITCODE -ne 0) { throw 'Codex image restore failed.' }
    } else {
        $codexDir = (Get-Item -LiteralPath 'docker/codex').FullName
        $lock = (Get-Item -LiteralPath (Join-Path $codexDir 'wheels.lock')).FullName
        if (-not $DryRun) {
            $existing = docker image ls --quiet --filter "reference=$backupImage"
            if ($LASTEXITCODE -ne 0) { throw 'Codex backup image lookup failed.' }
            if ($existing) { throw 'The Codex backup tag already exists.' }

            docker image tag $localImage $backupImage
            if ($LASTEXITCODE -ne 0) { throw 'Codex image backup failed.' }
        }

        $wheels = (New-Item -ItemType Directory -Path (Join-Path $codexDir 'wheels') -Force).FullName
        docker run --rm --mount "type=bind,source=$lock,target=/wheels.lock,readonly" `
            --mount "type=bind,source=$wheels,target=/wheels" `
            python:3.12.16-slim-trixie python -m pip download --require-hashes --only-binary=:all: `
            --no-cache-dir -r /wheels.lock --dest /wheels
        if ($LASTEXITCODE -ne 0) { throw 'Codex wheel download failed.' }
        if ($DryRun) { return }

        docker compose build codex
        if ($LASTEXITCODE -ne 0) { throw 'Codex image build failed.' }
    }

    docker compose up -d --no-deps --force-recreate --no-build --pull never codex
    if ($LASTEXITCODE -ne 0) { throw 'Codex service recreation failed.' }
} finally {
    Pop-Location
}
