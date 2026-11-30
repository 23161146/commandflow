# Diagramas de CommandFlow

Cada diagrama tiene dos versiones:

- **ASCII**: solo usa `+ - | > v`, así que puedes copiarlo a mano en papel, en una diapositiva o en draw.io.
- **Mermaid**: GitHub lo dibuja automáticamente al ver este archivo; también funciona en mermaid.live.

---

## 1. Pipeline completo

```
+-------------------+
| Usuario escribe   |
| ENCENDER luz_sala |
+---------+---------+
          |
          v
+---------+---------+        +---------------------+
| 1. LEXER          |--error->| Error léxico        |
| texto -> tokens   |        | (caracter invalido) |
+---------+---------+        +---------------------+
          |
          v
+---------+---------+        +---------------------+
| 2. PARSER         |--error->| Error sintáctico    |
| tokens -> AST     |        | (falta dispositivo) |
+---------+---------+        +---------------------+
          |
          v
+---------+---------+        +---------------------+
| 3. SEMANTICO      |--error->| Error semántico     |
| tabla de símbolos |        | (no existe / tipo)  |
+---------+---------+        +---------------------+
          |
          v
+---------+---------+
| 4. GENERADOR IR   |
| AST -> SET_STATE  |
+---------+---------+
          |
          v
+---------+---------+
| 5. OPTIMIZADOR    |
| R1 redundantes    |
| R2 sobrescritas   |
+---------+---------+
          |
          v
+---------+---------+
| 6. MAQUINA        |
|    VIRTUAL        |
+----+---------+----+
     |         |
     v         v
+----+---+  +--+-------------+
|Disposi-|  | Servicios:     |
|tivos   |  | notificaciones |
|(SQLite)|  | correo (SMTP)  |
+--------+  +----------------+
```

```mermaid
flowchart TD
    U["Usuario escribe una instrucción"] --> L["1. Lexer: texto a tokens"]
    L -->|error| EL["Error léxico"]
    L --> P["2. Parser: tokens a AST"]
    P -->|error| EP["Error sintáctico"]
    P --> S["3. Semántico: tabla de símbolos"]
    S -->|error| ES["Error semántico"]
    S --> G["4. Generador de IR"]
    G --> O["5. Optimizador: R1 y R2"]
    O --> V["6. Máquina virtual"]
    V --> D["Dispositivos (SQLite)"]
    V --> SV["Servicios: notificaciones y correo SMTP"]
```

---

## 2. Arquitectura de contenedores

```
 +-----------+      +--------------------+  /api  +--------------------+
 | Navegador |----->| frontend (nginx)   |------->| backend (FastAPI)  |
 |           |<-----| puerto 8080        |<-------| puerto 8000        |
 +-----------+      +--------------------+        +----+----------+----+
                                                       |          |
                                              SQLite   |          | SMTP :1025
                                                       v          v
                                              +--------+--+  +----+-----------+
                                              | volumen   |  | mailpit        |
                                              | /data     |  | web: 8025      |
                                              +-----------+  +----------------+
```

```mermaid
flowchart LR
    B["Navegador"] --> F["frontend nginx :8080"]
    F -->|/api| K["backend FastAPI :8000"]
    K --> DB[("SQLite en /data")]
    K -->|SMTP :1025| M["mailpit :8025"]
```

---

## 3. Autómata del analizador léxico

Cada círculo es un estado; entre paréntesis, lo que se emite al terminar.

```
                       letra, dígito o _
                          +-------+
                          |       |
                          v       |
  letra o _          +----+-------+--+
 +------------------>|     IDENT     |--otro--> emite IDENT, palabra
 |                   +---------------+          reservada o ESTADO
 |
 |   dígito          +---------------+
 +------------------>|    NUMBER     |--otro--> emite NUMBER
 |                   +---------------+    (con dígito se queda en NUMBER)
 |
+-+----+   comilla    +---------------+
|INICIO|------------>|    CADENA     |--comilla de cierre--> emite STRING
+-+----+             +---------------+    (con otro caracter se queda)
 |
 |   = o !           +---------------+
 +------------------>|   OPERADOR    |--segundo "="--> emite EQ o NEQ
 |                   +---------------+
 |
 |   cualquier otro caracter
 +------------------> ERROR LEXICO (se reporta y se continúa)

 Después de emitir un token, el autómata vuelve a INICIO.
```

Versión como tabla (más fácil de copiar a mano):

```
+---------+-------------------+----------------------------------+
| Estado  | Entrada           | Siguiente estado / acción        |
+---------+-------------------+----------------------------------+
| INICIO  | espacio o tab     | INICIO (se ignora)               |
| INICIO  | letra o _         | IDENT                            |
| INICIO  | dígito            | NUMBER                           |
| INICIO  | " o '             | CADENA                           |
| INICIO  | = o !             | OPERADOR                         |
| INICIO  | #                 | fin de línea (comentario)        |
| INICIO  | otro              | ERROR léxico                     |
| IDENT   | letra, dígito o _ | IDENT                            |
| IDENT   | otro              | emite token, vuelve a INICIO     |
| NUMBER  | dígito            | NUMBER                           |
| NUMBER  | otro              | emite NUMBER, vuelve a INICIO    |
| CADENA  | cualquiera        | CADENA                           |
| CADENA  | comilla de cierre | emite STRING, vuelve a INICIO    |
| OPERADOR| =  (tras = o !)   | emite EQ o NEQ, vuelve a INICIO  |
+---------+-------------------+----------------------------------+
```

```mermaid
stateDiagram-v2
    [*] --> Inicio
    Inicio --> Ident: letra o guion bajo
    Ident --> Ident: letra, digito o guion bajo
    Ident --> Inicio: otro caracter, emite token
    Inicio --> Number: digito
    Number --> Number: digito
    Number --> Inicio: otro caracter, emite NUMBER
    Inicio --> Cadena: comilla
    Cadena --> Cadena: cualquier caracter
    Cadena --> Inicio: comilla de cierre, emite STRING
    Inicio --> Operador: igual o signo de admiracion
    Operador --> Inicio: segundo igual, emite EQ o NEQ
    Inicio --> ErrorLexico: caracter no reconocido
    ErrorLexico --> Inicio: se reporta y continua
```

---

## 4. Árbol sintáctico (AST) de `SI temperatura > 30 ENTONCES ENCENDER ventilador1`

```
                 SI
                /  \
        CONDICION   ACCION
            |          |
            >        ENCENDER
           / \          |
 temperatura  30    ventilador1
```

```mermaid
flowchart TD
    SI --> C["CONDICIÓN"]
    SI --> A["ACCIÓN"]
    C --> GT[">"]
    GT --> d1["temperatura"]
    GT --> v["30"]
    A --> EN["ENCENDER"]
    EN --> d2["ventilador1"]
```

---

## 5. Validación semántica

```
            +----------------------+
            | ENCENDER <id>        |
            +----------+-----------+
                       |
                       v
              +--------+---------+   no   +------------------------------+
              | ¿Existe <id> en  |------->| ERROR: dispositivo no existe |
              | la tabla?        |        +------------------------------+
              +--------+---------+
                       | sí
                       v
              +--------+---------+   no   +------------------------------+
              | ¿El tipo admite  |------->| ERROR: operación incompatible|
              | ENCENDER?        |        | (ej. alarma1 no admite       |
              +--------+---------+        |  ENCENDER)                   |
                       | sí               +------------------------------+
                       v
        +--------------+----------------+
        | construirInstruccion          |
        | {tipo, operacion, dispositivo}|
        +-------------------------------+
```

```mermaid
flowchart TD
    A["ENCENDER id"] --> B{"¿Existe id en la tabla de símbolos?"}
    B -->|no| E1["Error: dispositivo no existe"]
    B -->|sí| C{"¿El tipo admite la operación?"}
    C -->|no| E2["Error: operación incompatible"]
    C -->|sí| D["construirInstruccion: tipo, operación, dispositivo"]
```

---

## 6. Decisión del optimizador para `SET_STATE d V`

```
          +-----------------------------+
          | llega SET_STATE d V         |
          +--------------+--------------+
                         |
                         v
           +-------------+-------------+  sí  +--------------------------+
           | ¿ya se sabe que d vale V  |----->| R1: eliminar esta        |
           | en este bloque?           |      | instrucción (redundante) |
           +-------------+-------------+      +--------------------------+
                         | no
                         v
           +-------------+-------------+  sí  +--------------------------+
           | ¿hay una escritura previa |----->| R2: eliminar la escritura|
           | a d que nadie ha leído?   |      | previa (sobrescrita)     |
           +-------------+-------------+      +--------------------------+
                         | no
                         v
              se conserva la instrucción

 Se "lee" d con GET_STATE o PRINT_STATE. NOTIFY, SEND_EMAIL y LIST_DEVICES
 son barreras. LABEL y JUMP_IF_FALSE cierran el bloque.
```

---

## 7. Ciclo de la máquina virtual

```
 +----------------+
 | pc = 0         |
 +-------+--------+
         |
         v
 +-------+--------+   HALT o fin   +-----------+
 | leer IR[pc]    |--------------->| terminar  |
 | pc = pc + 1    |                +-----------+
 +-------+--------+
         |
         v
 +-------+----------------------------+
 | SET_STATE  : validar y guardar     |
 | GET_STATE  : registro <- estado    |
 | COMPARE    : registro <- a op b    |
 | JUMP_IF_FALSE: si falso, pc=etiqueta|
 | NOTIFY / SEND_EMAIL / LIST / PRINT |
 +-------+----------------------------+
         |
         +----------> (volver a leer IR[pc])
```

---

## 8. Flujo de ramas en Git

```
 main     o------------------------------------------------o  v1.0
           \                                              /
 develop    o-----o------o------o------o------o----o-----o
             \   / \    / \    / \    / \    /
 feature/     lexer parser semantic ir-opt  vm ...  (un PR por módulo)
```

```mermaid
gitGraph
    commit id: "estructura inicial"
    branch develop
    checkout develop
    commit id: "base"
    branch feature/lexer
    commit id: "lexer"
    checkout develop
    merge feature/lexer
    branch feature/parser
    commit id: "parser y AST"
    checkout develop
    merge feature/parser
    branch feature/semantic
    commit id: "semántico"
    checkout develop
    merge feature/semantic
    branch feature/executor
    commit id: "VM y pipeline"
    checkout develop
    merge feature/executor
    checkout main
    merge develop tag: "v1.0"
```
