# CommandFlow

Centro de control simulado que interpreta **instrucciones escritas** (`ENCENDER led1`, `SI led1 == ENCENDIDO ENTONCES APAGAR led1`, …)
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
57 pruebas: lexer, parser, optimizador, los 13 escenarios obligatorios de la sección 16, equivalencia de optimizaciones y API.

## Lenguaje en una mirada

```
ENCENDER led1            APAGAR led1             ACTIVAR alarma1        DESACTIVAR alarma1
CONSULTAR led1           LISTAR DISPOSITIVOS     NOTIFICAR "Prueba"
ENVIAR CORREO A "usuario@ejemplo.com" MENSAJE "Hola"
SI led1 == ENCENDIDO ENTONCES APAGAR led1        # también soporta !=
```
Una instrucción por línea. Las palabras reservadas no distinguen mayúsculas. `#` inicia un comentario.
Dispositivos iniciales: `led1`, `led2` (LED), `alarma1` (ALARMA), `ventilador1` (VENTILADOR).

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
./scripts/subir_proyecto.sh https://github.com/TU_USUARIO/commandflow.git   # Linux / macOS / Git Bash
.\scripts\subir_proyecto.ps1 https://github.com/TU_USUARIO/commandflow.git  # Windows PowerShell
./scripts/crear_kanban.sh TU_USUARIO/commandflow @TU_USUARIO                  # tablero con una tarjeta por módulo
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
