# CommandFlow

Centro de control de un **hogar inteligente** simulado que interpreta **instrucciones escritas** (`ENCENDER luz_sala`, `SI temperatura > 30 ENTONCES ENCENDER ventilador1`, …)
usando un pipeline de compilador completo:

`Lexer → Parser → AST → Análisis semántico → IR → Optimizador → Máquina virtual → Interfaz web`

Proyecto integrador de Lenguajes y Autómatas II. Documentación técnica completa: [`docs/DOCUMENTACION.md`](docs/DOCUMENTACION.md).

## Ejecutar con Docker (recomendado)

```bash
docker compose up --build
```

| Servicio | URL |
|---|---|
| Aplicación (consola + dispositivos) | http://localhost:8080 |
| API REST (docs interactivas) | http://localhost:8000/docs |
| Mailpit (ver correos enviados) | http://localhost:8025 |

## Ejecutar sin Docker

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
FRONTEND_DIR=../frontend uvicorn app.main:app --reload  # abre http://localhost:8000
```
Para probar correos sin Docker, levanta Mailpit por separado (`docker run -p 8025:8025 -p 1025:1025 axllent/mailpit`) o
ignora el error de correo: el resto funciona sin SMTP.

## Pruebas

```bash
cd backend && pytest -v
```
87 pruebas: lexer, parser, optimizador, los escenarios obligatorios de la sección 16 (adaptados al hogar inteligente), sensores y comparaciones numéricas, equivalencia de optimizaciones y API.

## Lenguaje en una mirada

```
ENCENDER luz_sala        APAGAR luz_cocina       ABRIR puerta_principal  CERRAR puerta_principal
ACTIVAR alarma1          DESACTIVAR alarma1      CONSULTAR temperatura   LISTAR DISPOSITIVOS
AJUSTAR temperatura A 32                         NOTIFICAR "Llegué a casa"
ENVIAR CORREO A "usuario@ejemplo.com" MENSAJE "Puerta principal abierta"
SI temperatura > 30 ENTONCES ENCENDER ventilador1       # operadores: == != > < >= <=
SI puerta_principal == ABIERTA ENTONCES ACTIVAR alarma1
```
Una instrucción por línea. Las palabras reservadas no distinguen mayúsculas. `#` inicia un comentario.
Los operadores `>`, `<`, `>=`, `<=` solo aplican al sensor numérico; las luces, el ventilador, la puerta y la alarma se comparan con `==`/`!=` contra un estado de su tipo.

Dispositivos iniciales:

| Id | Tipo | Estado inicial | Comandos |
|---|---|---|---|
| `luz_sala`, `luz_cocina` | LUZ | apagada / encendida | `ENCENDER`, `APAGAR`, `CONSULTAR` |
| `ventilador1` | VENTILADOR | apagado | `ENCENDER`, `APAGAR`, `CONSULTAR` |
| `puerta_principal` | PUERTA | cerrada | `ABRIR`, `CERRAR`, `CONSULTAR` |
| `alarma1` | ALARMA | activada | `ACTIVAR`, `DESACTIVAR`, `CONSULTAR` |
| `temperatura` | SENSOR_TEMPERATURA | 24 °C | `AJUSTAR … A <número>`, `CONSULTAR` |

Para agregar otro tipo de dispositivo basta con añadirlo en `backend/app/catalog.py` (y, si usa un verbo nuevo, en el lexer/parser).

## Estructura

```
backend/app/   lexer.py parser.py ast_nodes.py semantic.py ir.py optimizer.py vm.py
               pipeline.py db.py mailer.py catalog.py main.py
backend/tests/ pruebas con pytest
frontend/      index.html (+ nginx.conf, Dockerfile)
docs/          DOCUMENTACION.md
docker-compose.yml
```

## Publicar el proyecto en GitHub

```bash
./scripts/subir_proyecto.sh https://github.com/23161146/commandflow.git   # Linux / macOS / Git Bash
.\scripts\subir_proyecto.ps1 https://github.com/23161146/commandflow.git  # Windows PowerShell
./scripts/crear_kanban.sh 23161146/commandflow @23161146                  # tablero con una tarjeta por módulo
```
El script crea una rama, un commit y un Pull Request por módulo (lista editable en `scripts/modulos.txt`).
Las fechas son las reales de ejecución. Diagramas del sistema en [`docs/DIAGRAMAS.md`](docs/DIAGRAMAS.md).

## Flujo de trabajo en equipo (Git y Kanban)

Ramas: `main` ← `develop` ← `feature/lexer`, `feature/parser`, `feature/semantic`, `feature/executor`, `feature/frontend`, `feature/docker`.
Cada cambio entra por Pull Request con revisión. Commits descriptivos (`feat(parser): soporta SI ... ENTONCES`).

Tablero Kanban (GitHub Projects), columnas **Por hacer / En progreso / En revisión / Hecho**. Tarjetas sugeridas
(cada una con descripción, responsable y criterios de aceptación):

1. Gramática y tokens · 2. Lexer · 3. Parser + AST · 4. Tabla de símbolos y semántico · 5. Generador de IR ·
6. Optimizador (2 reglas) · 7. Máquina virtual · 8. Persistencia · 9. Correo SMTP/Mailpit · 10. API REST ·
11. Frontend · 12. Pruebas automatizadas · 13. Docker Compose · 14. Documentación · 15. Demo final
