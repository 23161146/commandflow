# CommandFlow – Documentación técnica

## 1. Descripción del sistema

CommandFlow es una aplicación web que interpreta un **lenguaje de instrucciones propio** para controlar dispositivos simulados
(LED, ventilador, alarma) y servicios (notificaciones y correo). Cada instrucción pasa por: análisis léxico, sintáctico,
construcción del AST, análisis semántico con tabla de símbolos, generación de código intermedio (IR), optimización y
ejecución en una máquina virtual propia. El estado de los dispositivos, el historial y las notificaciones se persisten.

## 2. Arquitectura

```
Usuario ─► Frontend (HTML/JS, nginx) ─► API REST (FastAPI) ─► pipeline.process()
                                                    │
        ┌───────────────────────────────────────────┘
        ▼
  Lexer ─► Parser ─► AST ─► Semántico ─► Generador IR ─► Optimizador ─► VM ─┬─► Dispositivos simulados (SQLite)
  (procesamiento del lenguaje, sin efectos secundarios)    (ejecución)     └─► Servicios: Notificaciones (SQLite), Correo (SMTP → Mailpit)
```

Separación clave: las fases `lexer → optimizador` **no ejecutan nada ni tocan servicios** (solo leen la tabla de símbolos).
Únicamente la VM produce efectos. Para añadir un comando: token + producción + acción semántica + instrucción IR + caso en la VM.

| Módulo | Responsabilidad |
|---|---|
| `lexer.py` | Tokens y errores léxicos |
| `parser.py`, `ast_nodes.py` | Gramática, AST, errores sintácticos |
| `semantic.py` | Tabla de símbolos, acciones semánticas, errores semánticos |
| `ir.py` | Generación de IR |
| `optimizer.py` | Dos optimizaciones sobre IR |
| `vm.py` | Máquina virtual (ejecutor) |
| `db.py`, `mailer.py` | Persistencia y servicio de correo |
| `pipeline.py`, `main.py` | Orquestación y API REST |
| `catalog.py` | Tipos de dispositivo, operaciones y estados (fuente única de verdad) |

**Decisiones tecnológicas justificadas:** se usó **SQLite** en lugar de PostgreSQL (volumen de datos mínimo, cero configuración,
persiste en un volumen de Docker; el acceso está aislado en `db.py`, por lo que migrar a PostgreSQL solo exige cambiar esa clase)
y **HTML/JS puro** en lugar de React+TypeScript (una sola página, sin paso de compilación). Lexer, parser y VM se escribieron
a mano, sin generadores, para demostrar los autómatas.

## 3. Gramática formal (EBNF)

```ebnf
programa     = { SALTO } , instruccion , { SALTO , { SALTO } , instruccion } ;
instruccion  = accion | condicional ;
accion       = control | listar | notificar | correo ;
control      = ( "ENCENDER" | "APAGAR" | "ACTIVAR" | "DESACTIVAR" | "CONSULTAR" ) , IDENT ;
listar       = "LISTAR" , "DISPOSITIVOS" ;
notificar    = "NOTIFICAR" , STRING ;
correo       = "ENVIAR" , "CORREO" , "A" , STRING , "MENSAJE" , STRING ;
condicional  = "SI" , IDENT , ( "==" | "!=" ) , ESTADO , "ENTONCES" , accion ;
ESTADO       = "ENCENDIDO" | "APAGADO" | "ACTIVADA" | "DESACTIVADA" ;
```

Es una gramática **LL(1)**: el primer token decide la producción. Se implementa con descenso recursivo (una función por regla).
No se permite anidar `SI` dentro de `SI` (la acción del condicional es una `accion`) para mantener el alcance acotado.
`REPETIR` es opcional según el enunciado y **no está implementado**.

Recuperación de errores: ante un error sintáctico se descarta el resto de la línea y se continúa, por lo que se reportan
todos los errores de un programa en una sola pasada.

## 4. Tokens reconocidos

| Token | Lexema |
|---|---|
| `ENCENDER` `APAGAR` `ACTIVAR` `DESACTIVAR` `CONSULTAR` `LISTAR` `NOTIFICAR` `ENVIAR` | palabra reservada con ese nombre |
| `DISPOSITIVOS` `CORREO` `A` `MENSAJE` `SI` `ENTONCES` | palabra reservada |
| `ESTADO` | `ENCENDIDO`, `APAGADO`, `ACTIVADA`, `DESACTIVADA` |
| `IDENT` | `[A-Za-z_][A-Za-z0-9_]*` que no sea palabra reservada |
| `STRING` | texto entre `"..."` o `'...'` |
| `NUMBER` | `[0-9]+` |
| `EQ` / `NEQ` | `==` / `!=` |
| `NEWLINE` | fin de línea (se omiten líneas vacías) |

Las palabras reservadas **no distinguen mayúsculas**; los identificadores sí. Los comentarios van de `#` al fin de línea.
Cualquier otro carácter genera `Error léxico: Carácter '@' no reconocido.` con línea y columna. Otros errores léxicos:
cadena sin cerrar e identificador que inicia con dígito.

El lexer es un autómata finito: desde el estado inicial, la primera letra lleva al estado *identificador*, un dígito al estado
*número*, una comilla al estado *cadena*, `=`/`!` al estado de operador; cada estado consume mientras el carácter pertenezca a su clase.

## 5. Diseño del AST

Nodos (`ast_nodes.py`): `Program`, `ControlCmd(op, device)`, `ListCmd`, `NotifyCmd(message)`, `EmailCmd(to, message)`,
`Condition(device, operator, state)`, `IfStmt(condition, action)`. Ejemplo para `SI led1 == ENCENDIDO ENTONCES APAGAR led1`:

```
SI
├── CONDICIÓN
│   └── ==
│       ├── led1
│       └── ENCENDIDO
└── ACCIÓN
    └── APAGAR
        └── led1
```
Cada nodo conserva su número de línea para reportar errores semánticos.

## 6. Tabla de símbolos

Se construye en cada petición desde la base de datos (estado actual real). Cada entrada: `identificador → {tipo, estado, operaciones}`.

| Identificador | Tipo | Estado inicial | Operaciones permitidas |
|---|---|---|---|
| led1 | LED | APAGADO | ENCENDER, APAGAR, CONSULTAR |
| led2 | LED | ENCENDIDO | ENCENDER, APAGAR, CONSULTAR |
| alarma1 | ALARMA | ACTIVADA | ACTIVAR, DESACTIVAR, CONSULTAR |
| ventilador1 | VENTILADOR | APAGADO | ENCENDER, APAGAR, CONSULTAR |

## 7. Validaciones semánticas

Acciones semánticas (`SemanticAnalyzer`):

- `verificarDispositivo(id)`: el identificador existe. Error: *El dispositivo 'dispositivo99' no existe…*
- `verificarOperacion(op, dispositivo)`: la operación es válida para el tipo. Error: *Operación incompatible: 'alarma1' es de tipo ALARMA y no admite ENCENDER…*
- `verificarTipos(id, estado)` (condicionales): el estado comparado pertenece al tipo del dispositivo. `led1 == ACTIVADA` → *Error de tipos*.
- `validarCorreo(dest)`: el destinatario cumple la estructura `usuario@dominio.ext`.
- `validarMensaje`: notificaciones y correos no pueden ir vacíos.
- `construirInstruccion(...)`: produce la representación interna:

```json
{ "tipo": "CONTROL_DISPOSITIVO", "operacion": "ENCENDER", "dispositivo": "led1" }
```
Tipos: `CONTROL_DISPOSITIVO`, `CONSULTA_ESTADO`, `LISTAR_DISPOSITIVOS`, `NOTIFICACION`, `ENVIO_CORREO`, `CONDICIONAL`.

**Un programa se valida completo antes de ejecutar nada**: si una línea tiene error, ninguna se ejecuta y se reportan todos los errores.
La pestaña *Semántico* de la interfaz muestra la traza de acciones semánticas.

## 8. Representación intermedia (IR)

| Instrucción | Descripción |
|---|---|
| `GET_STATE t, dev` | Carga el estado de `dev` en el temporal `t` |
| `SET_STATE dev, ON\|OFF` | Modifica el estado (ON/OFF se traduce según el tipo: LED → ENCENDIDO/APAGADO, ALARMA → ACTIVADA/DESACTIVADA) |
| `COMPARE t, a, op, b` | `t ← (a op b)` con `op` ∈ {`==`, `!=`} |
| `JUMP_IF_FALSE t, L` | Salta a `L` si `t` es falso |
| `LABEL L` | Etiqueta de destino |
| `NOTIFY "msg"` | Registra una notificación |
| `SEND_EMAIL "to", "msg"` | Solicita el envío de un correo |
| `LIST_DEVICES` | Emite el listado de dispositivos |
| `PRINT_STATE t, dev` | Emite el estado cargado en `t` |
| `HALT` | Fin de la ejecución |

Ejemplo: `SI led1 == ENCENDIDO ENTONCES APAGAR led1`

```
GET_STATE t1 led1
COMPARE t2 t1 == ENCENDIDO
JUMP_IF_FALSE t2 L1
SET_STATE led1 OFF
L1:
HALT
```
`CONSULTAR x` genera `GET_STATE t x` + `PRINT_STATE t x`. Cada instrucción IR conserva la línea de origen.

## 9. Optimizaciones

Se aplican por **bloque básico** (un bloque termina en `LABEL`, `JUMP_IF_FALSE` o `HALT`; nunca se optimiza a través del flujo de control).

**R1 – Eliminación de instrucciones redundantes.** `SET_STATE d V` se elimina si la última escritura a `d` en el bloque ya fue `V`.
*Por qué conserva el comportamiento:* `SET_STATE` se define como asignación **idempotente**; repetirla no cambia el estado ni genera efectos externos.

```
SET_STATE led1 ON            SET_STATE led1 ON
SET_STATE led1 ON     ──►
```

**R2 – Eliminación de asignaciones sobrescritas.** `SET_STATE d V1 … SET_STATE d V2` elimina la primera si entre ambas el dispositivo no se observa.
*Por qué conserva el comportamiento:* el valor transitorio `V1` jamás se lee, así que el estado final y todo lo observable son idénticos.

```
SET_STATE led1 ON
SET_STATE led1 OFF    ──►    SET_STATE led1 OFF
```

**Condiciones de seguridad (cuándo NO se optimiza):**
- Si entre las dos escrituras hay `GET_STATE d` o `PRINT_STATE d` (lectura intermedia).
- Si hay `LIST_DEVICES`, `NOTIFY` o `SEND_EMAIL` entre ellas: se tratan como barrera de forma conservadora, pues el sistema podría registrar o mostrar cambios en ese momento.
- Entre bloques (saltos y etiquetas).
- `SEND_EMAIL` y `NOTIFY` jamás se eliminan ni se reordenan.

Cuando una instrucción se omite, la interfaz muestra la línea como *Omitida*, indicando la regla y el motivo. La equivalencia se comprueba
con pruebas automatizadas (`test_optimizacion_conserva_resultados`): 8 programas se ejecutan con y sin optimización y se comparan
estado final de dispositivos, salidas de consulta/listado, correos enviados y notificaciones.

## 10. Funcionamiento del ejecutor (máquina virtual)

`VM.run(código)` resuelve las etiquetas a índices y ejecuta con un contador de programa (`pc`) y un banco de registros (temporales `t1, t2…`).
Límite de 10 000 pasos para evitar bucles. Para `SET_STATE`: 1) identifica la operación, 2) obtiene el dispositivo de la BD,
3) valida el estado solicitado contra el tipo, 4) actualiza el estado, 5) guarda el resultado, 6) lo devuelve a la interfaz.
`SEND_EMAIL` delega en el servicio SMTP; si el servidor no responde, la instrucción termina con *Error de ejecución* sin romper la VM.
La respuesta incluye la traza de instrucciones IR ejecutadas.

## 11. Modelo de base de datos (SQLite)

```
devices(id TEXT PK, tipo TEXT, estado TEXT)
history(id INTEGER PK AUTOINCREMENT, ts TEXT, source TEXT, ok INTEGER, summary TEXT /* JSON */)
notifications(id INTEGER PK AUTOINCREMENT, ts TEXT, message TEXT)
```
`devices` se inicializa con los cuatro dispositivos del catálogo. El archivo vive en el volumen `dbdata` de Docker, por lo que sobrevive a reinicios.

## 12. API REST

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/execute` | `{ "source": "...", "dry_run": false, "optimize": true }` → tokens, AST, IR, optimizaciones, resultados, dispositivos y errores |
| GET | `/api/devices` | Estado actual de dispositivos |
| GET | `/api/history` | Historial de ejecuciones |
| GET | `/api/notifications` | Notificaciones registradas |
| POST | `/api/reset` | Restablece dispositivos y borra historial |

## 13. Instalación

Ver `README.md` (Docker Compose o ejecución local). Requisitos: Docker Desktop, o Python 3.11+.

## 14. Evidencia de pruebas (sección 16 del enunciado)

| Entrada | Resultado esperado | Prueba |
|---|---|---|
| `ENCENDER led1` | LED encendido | `test_encender_led` |
| `APAGAR led1` | LED apagado | `test_apagar_led` |
| `ACTIVAR alarma1` | Alarma activada | `test_activar_alarma` |
| `DESACTIVAR alarma1` | Alarma desactivada | `test_desactivar_alarma` |
| `CONSULTAR led1` | Estado actual | `test_consultar` |
| `LISTAR DISPOSITIVOS` | Lista de dispositivos | `test_listar` |
| `ENCENDER dispositivo99` | Error semántico | `test_error_semantico_dispositivo_inexistente` |
| `ENCENDER alarma1` | Operación incompatible | `test_error_operacion_incompatible` |
| `ENCENDER` | Error sintáctico | `test_error_sintactico` |
| `ENCENDER led1@` | Error léxico | `test_error_lexico` |
| `NOTIFICAR "Prueba"` | Notificación registrada | `test_notificar` |
| `ENVIAR CORREO A …` | Correo en SMTP de pruebas | `test_enviar_correo` (+ visible en Mailpit) |
| `SI led1 == ENCENDIDO ENTONCES APAGAR led1` | Ejecución condicional | `test_condicional_verdadero/falso` |
| Optimizaciones | Mismos resultados | `test_optimizacion_conserva_resultados` |
