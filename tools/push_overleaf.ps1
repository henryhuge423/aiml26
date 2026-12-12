[CmdletBinding()]
param(
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$checkout = Join-Path $projectRoot 'docs/final-report/overleaf'
$tokenFile = Join-Path $projectRoot '.secrets/overleaf.token'
$expectedUrl = 'https://git@git.overleaf.com/6b1ba6d693403a8d083172d1'

$pushUrls = @(git -C $checkout remote get-url --push --all origin)
if ($LASTEXITCODE -ne 0 -or $pushUrls.Count -ne 1 -or $pushUrls[0] -cne $expectedUrl) {
    throw 'The checkout must have exactly one origin push URL for GlauCoDoc – Group 11 Final Report.'
}
if (-not (Test-Path -LiteralPath $tokenFile -PathType Leaf)) {
    throw 'The Overleaf Git token was not found in .secrets/overleaf.token.'
}
if ([IO.File]::ReadAllText($tokenFile).TrimEnd("`r", "`n") -cnotmatch '\Aolp_[A-Za-z0-9_-]+\z') {
    throw '.secrets/overleaf.token must contain a single Overleaf Git token.'
}

$status = git -C $checkout status --porcelain
if ($LASTEXITCODE -ne 0) {
    throw 'Could not check the local Overleaf checkout.'
}
if ($status) {
    Write-Warning 'The checkout has uncommitted changes. Only commits on local main are included in this push.'
}

# Git calls the helper only for this HTTPS host. Only the file path is passed in the environment.
$helper = @'
!f() { if [ "$1" = get ]; then printf 'username=git\npassword='; tr -d '\r\n' < "$EYE_SENTINEL_OVERLEAF_TOKEN_FILE"; printf '\n'; fi; }; f
'@
$gitOptions = @(
    '-C', $checkout,
    '-c', 'credential.helper=',
    '-c', "credential.https://git.overleaf.com.helper=$helper",
    '-c', 'core.askPass=',
    '-c', 'http.followRedirects=false',
    'push', '--porcelain'
)
if ($DryRun) { $gitOptions += '--dry-run' }

$previousTokenFile = $env:EYE_SENTINEL_OVERLEAF_TOKEN_FILE
$previousTerminalPrompt = $env:GIT_TERMINAL_PROMPT
$previousAskPass = $env:GIT_ASKPASS
try {
    $env:EYE_SENTINEL_OVERLEAF_TOKEN_FILE = $tokenFile
    $env:GIT_TERMINAL_PROMPT = '0'
    $env:GIT_ASKPASS = $null
    & git @gitOptions origin 'refs/heads/main:refs/heads/main'
    if ($LASTEXITCODE -ne 0) {
        throw 'Overleaf push failed. If Git reports a non-fast-forward update, fetch origin, review its changes and reconcile main before retrying.'
    }
} finally {
    $env:EYE_SENTINEL_OVERLEAF_TOKEN_FILE = $previousTokenFile
    $env:GIT_TERMINAL_PROMPT = $previousTerminalPrompt
    $env:GIT_ASKPASS = $previousAskPass
}
