# Publica CommandFlow en GitHub modulo por modulo (version PowerShell para Windows).
# Una rama, un commit y un Pull Request por modulo. Las fechas son las REALES; no se modifica ninguna.
#
# Uso (desde la raiz del proyecto):
#   .\scripts\subir_proyecto.ps1 https://github.com/TU_USUARIO/commandflow.git
#   .\scripts\subir_proyecto.ps1 -DryRun     # solo muestra lo que haria
#   .\scripts\subir_proyecto.ps1 -Local      # fusiona localmente, sin Pull Requests
param([string]$Remote = "", [switch]$DryRun, [switch]$Local)
$ErrorActionPreference = "Stop"

function Run {
  Write-Host ("+ " + ($args -join " ")) -ForegroundColor DarkGray
  if (-not $DryRun) {
    $rest = @(); if ($args.Count -gt 1) { $rest = $args[1..($args.Count - 1)] }
    & $args[0] @rest
    if ($LASTEXITCODE -ne 0) { throw "Fallo: $($args -join ' ')" }
  }
}
function HasOrigin { (git remote 2>$null) -contains "origin" }
function WebUrl { (git remote get-url origin) -replace '^git@github.com:', 'https://github.com/' -replace '\.git$', '' }

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Instala git primero." }
if (-not $DryRun -and (-not (git config user.name) -or -not (git config user.email))) {
  Write-Host 'Configura tu identidad: git config --global user.name "Tu Nombre"; git config --global user.email "tu@correo.com"'
  exit 1
}
if (-not (Test-Path scripts/modulos.txt)) { throw "Ejecuta el script desde la raiz del proyecto." }

$mode = "web"
if ($Local) { $mode = "local" }
elseif ((Get-Command gh -ErrorAction SilentlyContinue)) { gh auth status *> $null; if ($LASTEXITCODE -eq 0) { $mode = "gh" } }
Write-Host "Modo: $mode"

if (-not (Test-Path .git)) { Run git init -b main }
if ($Remote -and -not (HasOrigin)) { Run git remote add origin $Remote }
if ($mode -ne "local" -and -not $DryRun -and -not (HasOrigin)) { throw "Falta la URL del repositorio (primer argumento)." }
function Push($b) { if (HasOrigin) { Run git push -u origin $b } }

function Integrar($from, $to, $title, $body) {
  switch ($mode) {
    "gh"    { Run gh pr create --base $to --head $from --title $title --body $body
              Run gh pr merge $from --merge
              Run git checkout $to; Run git pull origin $to }
    "web"   { Write-Host "`n>>> Abre este enlace, crea el Pull Request (base: $to), revisalo y haz Merge:"
              Write-Host "    $(WebUrl)/compare/$to...$($from)?expand=1"
              Write-Host "    Titulo sugerido: $title"
              Read-Host ">>> Cuando hayas hecho Merge, presiona Enter para continuar"
              Run git checkout $to; Run git pull origin $to }
    "local" { Run git checkout $to; Run git merge --no-ff $from -m "Merge $from into $to"
              if (HasOrigin) { Run git push origin $to } }
  }
}

# --- main: estructura inicial ---
Run git checkout -B main
Run git add README.md .gitignore scripts
Run git commit -m "chore: estructura inicial del repositorio y README"
Push main
Run git checkout -b develop
Push develop

# --- un modulo por rama ---
foreach ($line in Get-Content scripts/modulos.txt -Encoding UTF8) {
  if ($line.Trim() -eq "" -or $line.StartsWith("#")) { continue }
  $f = $line.Split("|")
  $branch, $msg, $title = $f[0], $f[1], $f[2]
  $body = $f[3] -replace '\\n', "`n"
  $paths = $f[4].Split(" ", [StringSplitOptions]::RemoveEmptyEntries)
  Write-Host "`n=== $branch ==="
  Run git checkout develop
  Run git checkout -b $branch
  Run git add @paths
  Run git commit -m $msg -m $body
  Push $branch
  Integrar $branch "develop" $title $body
}

# --- version final ---
Write-Host "`n=== Version 1.0: develop -> main ==="
if ($mode -ne "local" -and -not $DryRun) {
  Run git checkout develop
  Integrar "develop" "main" "Release 1.0: CommandFlow completo" "Integra todos los modulos del proyecto."
} else {
  Run git checkout main; Run git merge --no-ff develop -m "Release 1.0: CommandFlow completo"
  if (HasOrigin) { Run git push origin main }
}
Run git tag -a v1.0 -m "CommandFlow 1.0"
if (HasOrigin) { Run git push origin v1.0 }
Write-Host "`nListo. Revisa el historial con: git log --graph --oneline --all"
