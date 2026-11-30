"""Análisis semántico: tabla de símbolos + acciones semánticas.

Cada instrucción del AST se valida contra la tabla de símbolos y se convierte
en una representación interna (dict) lista para generar código intermedio.
Todo el programa se valida ANTES de ejecutar cualquier acción.
"""
import re
from .catalog import TYPE_CATALOG, EQUALITY_OPS, fmt_number
from .errors import CompileError
from .ast_nodes import ControlCmd, SetValueCmd, ListCmd, NotifyCmd, EmailCmd, IfStmt

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")


class SymbolTable:
    """identificador -> {tipo, estado, operaciones}"""

    def __init__(self, devices):
        self._d = {}
        for dev in devices:
            info = TYPE_CATALOG[dev["tipo"]]
            self._d[dev["id"]] = {"id": dev["id"], "tipo": dev["tipo"],
                                  "estado": dev["estado"], "operaciones": list(info.ops)}

    def lookup(self, ident):
        return self._d.get(ident)

    def to_list(self):
        return list(self._d.values())


class SemanticAnalyzer:
    def __init__(self, symtab: SymbolTable):
        self.symtab = symtab
        self.errors = []
        self.trace = []            # registro de acciones semánticas (para mostrar/documentar)

    def _err(self, msg, line):
        self.errors.append(CompileError("semántico", msg, line, 0))

    def _log(self, line, action, ok=True):
        self.trace.append({"line": line, "action": action, "ok": ok})

    # --- acciones semánticas básicas ---
    def verificarDispositivo(self, ident, line):
        dev = self.symtab.lookup(ident)
        if dev is None:
            self._log(line, f'verificarDispositivo("{ident}")', False)
            self._err(f"El dispositivo '{ident}' no existe en la tabla de símbolos.", line)
            return None
        self._log(line, f'verificarDispositivo("{ident}") -> {dev["tipo"]}')
        return dev

    def verificarOperacion(self, op, dev, line):
        if op not in dev["operaciones"]:
            self._log(line, f'verificarOperacion("{op}", "{dev["id"]}")', False)
            self._err(f"Operación incompatible: '{dev['id']}' es de tipo {dev['tipo']} y no admite {op}. "
                      f"Operaciones permitidas: {', '.join(dev['operaciones'])}.", line)
            return False
        self._log(line, f'verificarOperacion("{op}", "{dev["id"]}")')
        return True

    # --- recorrido ---
    def analyze(self, program):
        out = [x for x in (self._instr(i) for i in program.instructions) if x is not None]
        return out

    def _instr(self, node):
        if isinstance(node, IfStmt):
            return self._if(node)
        return self._action(node)

    def _action(self, node):
        ln = node.line
        if isinstance(node, ControlCmd):
            dev = self.verificarDispositivo(node.device, ln)
            if dev is None or not self.verificarOperacion(node.op, dev, ln):
                return None
            self._log(ln, f'construirInstruccion("{node.op}", "{node.device}")')
            tipo = "CONSULTA_ESTADO" if node.op == "CONSULTAR" else "CONTROL_DISPOSITIVO"
            return {"tipo": tipo, "operacion": node.op, "dispositivo": node.device, "line": ln}
        if isinstance(node, SetValueCmd):
            dev = self.verificarDispositivo(node.device, ln)
            if dev is None or not self.verificarOperacion("AJUSTAR", dev, ln):
                return None
            info = TYPE_CATALOG[dev["tipo"]]
            value = float(node.value)
            if not info.lo <= value <= info.hi:              # validación de rango
                self._log(ln, f'verificarRango("{node.device}", {node.value})', False)
                self._err(f"Valor fuera de rango: '{node.device}' admite de {fmt_number(info.lo)} a "
                          f"{fmt_number(info.hi)} {info.unit}; se recibió {node.value}.", ln)
                return None
            self._log(ln, f'verificarRango("{node.device}", {node.value})')
            self._log(ln, f'construirInstruccion("AJUSTAR", "{node.device}", {node.value})')
            return {"tipo": "AJUSTE_VALOR", "operacion": "AJUSTAR", "dispositivo": node.device,
                    "valor": fmt_number(value), "line": ln}
        if isinstance(node, ListCmd):
            self._log(ln, 'construirInstruccion("LISTAR")')
            return {"tipo": "LISTAR_DISPOSITIVOS", "line": ln}
        if isinstance(node, NotifyCmd):
            if not node.message.strip():
                self._err("El mensaje de la notificación no puede estar vacío.", ln)
                return None
            self._log(ln, f'validarMensaje("{node.message}")')
            return {"tipo": "NOTIFICACION", "mensaje": node.message, "line": ln}
        if isinstance(node, EmailCmd):
            ok = True
            if not EMAIL_RE.match(node.to):
                self._log(ln, f'validarCorreo("{node.to}")', False)
                self._err(f"Estructura de correo inválida: '{node.to}'.", ln)
                ok = False
            else:
                self._log(ln, f'validarCorreo("{node.to}")')
            if not node.message.strip():
                self._err("El mensaje del correo no puede estar vacío.", ln)
                ok = False
            if not ok:
                return None
            return {"tipo": "ENVIO_CORREO", "destinatario": node.to, "mensaje": node.message, "line": ln}
        return None

    def _tipos(self, c, dev, ln):
        """Comprobación de tipos de la condición: el operando y el operador deben ser
        compatibles con el tipo del dispositivo (sensor numérico vs. dispositivo de estados)."""
        info = TYPE_CATALOG[dev["tipo"]]
        call = f'verificarTipos("{c.device}", {c.operator}, {c.value})'
        problem = None
        if info.numeric:
            if c.vtype != "NUMBER":
                problem = (f"Error de tipos: '{c.device}' es {dev['tipo']} (valor numérico, {info.unit}) "
                           f"y debe compararse con un número, no con {c.value}.")
        else:
            if c.vtype != "ESTADO":
                problem = (f"Error de tipos: '{c.device}' es {dev['tipo']} y sus estados son "
                           f"{'/'.join(info.states)}; no puede compararse con el número {c.value}.")
            elif c.operator not in EQUALITY_OPS:
                problem = (f"Error de tipos: el operador '{c.operator}' solo aplica a sensores numéricos; "
                           f"'{c.device}' ({dev['tipo']}) admite únicamente == y !=.")
            elif c.value not in info.states:
                problem = (f"Error de tipos: '{c.device}' es {dev['tipo']} y sus estados son "
                           f"{'/'.join(info.states)}; no puede compararse con {c.value}.")
        self._log(ln, call, problem is None)
        if problem:
            self._err(problem, ln)
        return problem is None

    def _if(self, node):
        c, ln = node.condition, node.line
        dev = self.verificarDispositivo(c.device, ln)
        cond_ok = dev is not None
        if dev is not None:
            cond_ok = self._tipos(c, dev, ln)
        action = self._action(node.action)                   # se valida siempre para reportar todo
        if not cond_ok or action is None:
            return None
        return {"tipo": "CONDICIONAL", "line": ln,
                "condicion": {"dispositivo": c.device, "operador": c.operator,
                              "valor": fmt_number(c.value) if c.vtype == "NUMBER" else c.value},
                "accion": action}


def analyze(program, symtab):
    sa = SemanticAnalyzer(symtab)
    result = sa.analyze(program)
    return result, sa.errors, sa.trace
