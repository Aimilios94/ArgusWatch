# Owner entry point. Run without -Apply to review the paths and approval digest.
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)]
    [ValidateSet('Import', 'Install', 'Restore')]
    [string] $Operation,

    [Parameter(Mandatory)]
    [ValidatePattern('^(?:[a-f0-9]{40}|[a-f0-9]{64})$')]
    [string] $ExpectedHead,

    [string] $Root = (Split-Path -Parent $PSScriptRoot),
    [string] $SourceHead,
    [string] $DotExport,
    [string] $Receipt,
    [string] $ApprovalDigest,
    [switch] $Apply
)

$ErrorActionPreference = 'Stop'
$Root = [IO.Path]::GetFullPath($Root)
$Operation = [Globalization.CultureInfo]::InvariantCulture.TextInfo.ToTitleCase($Operation.ToLowerInvariant())
if ((($DotExport -or $SourceHead) -and $Operation -ne 'Import') -or ($Receipt -and $Operation -ne 'Restore')) {
    throw 'Use -DotExport and -SourceHead with Import, and -Receipt with Restore.'
}
if ($Apply -and $ApprovalDigest -cnotmatch '^[a-f0-9]{64}$') {
    throw 'Supply the digest of the reviewed dry run with -ApprovalDigest.'
}

$helper = Join-Path $PSScriptRoot 'migration_manifest.py'
$toolRoot = Split-Path -Parent $PSScriptRoot
$common = @($Operation, '--root', $Root, '--head', $ExpectedHead)
if ($DotExport) {
    if (-not [IO.Path]::IsPathRooted($DotExport)) {
        $DotExport = Join-Path $Root $DotExport
    }
    $common += @('--dot-export', [IO.Path]::GetFullPath($DotExport))
}
if ($Receipt) { $common += @('--receipt', $Receipt) }
if ($SourceHead) { $common += @('--source-head', $SourceHead) }

function Invoke-Manifest([string] $Step) {
    $arguments = @($helper, $Step) + $common
    if ($Apply) { $arguments += @('--approved', $ApprovalDigest) }
    $output = & uv run --offline --no-sync --no-env-file --project $toolRoot python @arguments
    if ($LASTEXITCODE -ne 0) { throw "Migration $Step failed." }
    $output -join "`n"
}

# Serialize invocations over the workspace, including the native copy stage.
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $rootDigest = [BitConverter]::ToString($sha.ComputeHash(
        [Text.Encoding]::UTF8.GetBytes($Root.TrimEnd('\', '/').ToUpperInvariant())
    )).Replace('-', '')
} finally {
    $sha.Dispose()
}
$mutex = [Threading.Mutex]::new($false, "Local\ArgusWatch.SharedCore.$rootDigest")
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) }
    catch [Threading.AbandonedMutexException] { $locked = $true }
    if (-not $locked) { throw 'Another migration is in progress in this checkout.' }

    $preview = Invoke-Manifest 'plan'
    $preview
    if ($Apply) {
        $plan = ConvertFrom-Json -InputObject $preview
        if ($plan.digest -cne $ApprovalDigest) { throw 'The operation list changed after approval.' }
        foreach ($script in $plan.manifest.scripts.PSObject.Properties) {
            $actual = (Get-FileHash -LiteralPath (Join-Path $toolRoot $script.Name) -Algorithm SHA256).Hash
            if ($actual.ToLowerInvariant() -cne $script.Value) { throw 'The invoked migration code differs from the plan.' }
        }
        if ($plan.manifest.files.Count -gt 0 -or $plan.manifest.interrupted) {
            $staging = Invoke-Manifest 'prepare' | ConvertFrom-Json
            try {
                foreach ($copy in $staging.copies) {
                    Copy-Item -LiteralPath $copy.source -Destination $copy.target
                }
                Invoke-Manifest 'finish'
            } catch {
                throw "Migration interrupted. Inspect the error and rehearse Restore for receipt $ApprovalDigest. $_"
            }
        }
    }
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
