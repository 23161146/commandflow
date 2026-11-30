#!/usr/bin/env bash
# Crea un tablero (GitHub Projects) y una tarjeta (issue) por módulo con descripción, responsable y criterios.
# Requiere GitHub CLI: gh auth login  y  gh auth refresh -s project
# Uso: ./scripts/crear_kanban.sh USUARIO/REPO @responsable
# Las tarjetas se crean con la fecha real de hoy. Muévelas de columna conforme avances.
set -euo pipefail
REPO="${1:?Uso: $0 USUARIO/REPO @responsable}"; WHO="${2:-@me}"
OWNER="${REPO%%/*}"

PROJ_URL=$(gh project create --owner "$OWNER" --title "CommandFlow" --format json --jq '.url')
NUM="${PROJ_URL##*/}"
echo "Tablero creado: $PROJ_URL"
echo "Nota: el tablero trae Todo / In Progress / Done. Añade la columna 'En revisión' desde la web (campo Status)."

card() {  # título | descripción | criterios
  local url
  url=$(gh issue create --repo "$REPO" --title "$1" --assignee "${WHO#@}" \
        --body "**Descripción:** $2

**Responsable:** $WHO

**Criterios de aceptación:**
$3")
  gh project item-add "$NUM" --owner "$OWNER" --url "$url" >/dev/null
  echo "  + $1"
}

card "Gramática y tokens" "Definir catálogo de comandos, EBNF y tokens." "- Gramática documentada
- Tokens listados"
card "Lexer" "Analizador léxico con errores por línea y columna." "- Detecta '@' como error léxico
- Tests en verde"
card "Parser y AST" "Parser LL(1) y construcción del AST." "- ENCENDER sin dispositivo da error sintáctico
- AST dibujable"
card "Tabla de símbolos y semántico" "Validaciones contra la tabla de símbolos." "- Dispositivo inexistente y operación incompatible detectados"
card "Generador de IR" "Traducción del AST validado a instrucciones intermedias." "- IR del condicional con JUMP_IF_FALSE"
card "Optimizador" "Dos optimizaciones con justificación." "- R1 y R2 con pruebas de equivalencia"
card "Máquina virtual" "Ejecuta el IR y actualiza dispositivos." "- Los 13 escenarios obligatorios pasan"
card "Persistencia" "SQLite para dispositivos, historial y notificaciones." "- El estado sobrevive a reinicios"
card "Correo SMTP / Mailpit" "Envío de correo a servidor de pruebas." "- Correo visible en http://localhost:8025"
card "API REST" "Endpoints de ejecución, dispositivos e historial." "- /docs funcional"
card "Frontend" "Consola, panel de dispositivos y resultados." "- LED cambia de estado al ejecutar"
card "Pruebas automatizadas" "Suite pytest completa." "- pytest en verde"
card "Docker Compose" "Contenedores de frontend, backend y mailpit." "- docker compose up --build funciona en otra computadora"
card "Documentación" "Documentación técnica y diagramas." "- Cubre la sección 17 del enunciado"
card "Demo final" "Preparar la demostración." "- Guion probado de principio a fin"
