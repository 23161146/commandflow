#!/usr/bin/env bash
# Publica CommandFlow en GitHub módulo por módulo: una rama, un commit y un Pull Request por módulo.
# Las fechas son las REALES del momento en que ejecutas el script. No se modifica ninguna fecha.
#
# Uso (desde la raíz del proyecto):
#   ./scripts/subir_proyecto.sh https://github.com/TU_USUARIO/commandflow.git
#   ./scripts/subir_proyecto.sh --dry-run          # solo muestra lo que haría
#   ./scripts/subir_proyecto.sh --local            # fusiona localmente, sin Pull Requests
#
# Con GitHub CLI (gh) autenticado, los PR se crean y fusionan solos.
# Sin gh, el script te da el enlace de cada PR y espera a que lo fusiones en la web.
set -euo pipefail

REMOTE=""; DRY=0; MODE="auto"
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --local)   MODE="local" ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *)         REMOTE="$a" ;;
  esac
done

run() { echo "+ $*"; [ "$DRY" = 1 ] || "$@"; }
has_origin() { git remote 2>/dev/null | grep -qx origin; }
web_url() { git remote get-url origin | sed -E 's#^git@github.com:#https://github.com/#; s#\.git$##'; }

command -v git >/dev/null || { echo "Instala git primero."; exit 1; }
if [ "$DRY" = 0 ] && { [ -z "$(git config user.name || true)" ] || [ -z "$(git config user.email || true)" ]; }; then
  echo "Configura tu identidad antes (para que los commits queden a tu nombre):"
  echo '  git config --global user.name "Tu Nombre"'
  echo '  git config --global user.email "tu_correo@ejemplo.com"'
  exit 1
fi
[ -f scripts/modulos.txt ] || { echo "Ejecuta el script desde la raíz del proyecto."; exit 1; }

if [ "$MODE" = auto ]; then
  if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then MODE=gh; else MODE=web; fi
fi
echo "Modo: $MODE"

[ -d .git ] || run git init -b main
if [ -n "$REMOTE" ] && ! has_origin; then run git remote add origin "$REMOTE"; fi
if [ "$MODE" != local ] && [ "$DRY" = 0 ] && ! has_origin; then
  echo "Falta la URL del repositorio. Ejemplo: ./scripts/subir_proyecto.sh https://github.com/usuario/commandflow.git"; exit 1
fi
push() { if has_origin; then run git push -u origin "$1"; fi; }

# --- main: estructura inicial ---
run git checkout -B main
run git add README.md .gitignore scripts
git rev-parse HEAD >/dev/null 2>&1 || run git commit -m "chore: estructura inicial del repositorio y README"
push main
run git checkout -B develop
push develop

integrar() {   # $1 = rama origen, $2 = rama destino, $3 = título, $4 = cuerpo
  local from="$1" to="$2" title="$3" body="$4"
  case "$MODE" in
    gh)
      run gh pr create --base "$to" --head "$from" --title "$title" --body "$body"
      run gh pr merge "$from" --merge
      run git checkout "$to"; run git pull origin "$to" ;;
    web)
      echo; echo ">>> Abre este enlace, crea el Pull Request (base: $to), revísalo y haz Merge:"
      echo "    $(web_url)/compare/$to...$from?expand=1"
      echo "    Título sugerido: $title"
      read -r -p ">>> Cuando hayas hecho Merge, presiona Enter para continuar... "
      run git checkout "$to"; run git pull origin "$to" ;;
    local)
      run git checkout "$to"; run git merge --no-ff "$from" -m "Merge $from into $to"
      if has_origin; then run git push origin "$to"; fi ;;
  esac
}

# --- un módulo por rama ---
while IFS='|' read -r branch msg title body paths; do
  case "$branch" in ''|\#*) continue ;; esac
  body="$(printf '%b' "$body")"
  echo; echo "=== $branch ==="
  run git checkout develop
  run git checkout -b "$branch"
  # shellcheck disable=SC2086
  run git add $paths
  run git commit -m "$msg" -m "$body"
  push "$branch"
  integrar "$branch" develop "$title" "$body"
done < scripts/modulos.txt

# --- versión final: develop -> main ---
echo; echo "=== Versión 1.0: develop -> main ==="
if [ "$MODE" != local ] && [ "$DRY" = 0 ]; then
  run git checkout develop
  integrar develop main "Release 1.0: CommandFlow completo" "Integra todos los módulos del proyecto."
else
  run git checkout main; run git merge --no-ff develop -m "Release 1.0: CommandFlow completo"
  if has_origin; then run git push origin main; fi
fi
run git tag -a v1.0 -m "CommandFlow 1.0"
if has_origin; then run git push origin v1.0; fi
echo; echo "Listo. Revisa el historial con: git log --graph --oneline --all"
