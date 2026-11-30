"""Generación de código intermedio (tres direcciones simplificado).

Conjunto de instrucciones IR:
  GET_STATE  t, dev            t <- estado de dev
  SET_STATE  dev, ON|OFF       asigna estado (idempotente)
  SET_VALUE  dev, n            fija la lectura numérica de un sensor simulado
  COMPARE    t, a, op, b       t <- (a op b)       op en {==, !=, >, <, >=, <=}
  JUMP_IF_FALSE t, L           salta a L si t es falso
  LABEL      L                 etiqueta (pseudo-instrucción)
  NOTIFY     "msg"             registra una notificación
  SEND_EMAIL "to", "msg"       solicita envío al servicio de correo
  LIST_DEVICES                 emite el listado de dispositivos
  PRINT_STATE t, dev           emite el estado cargado en t
  HALT                         fin de programa
"""
import json
from dataclasses import dataclass, field
from typing import List
from .catalog import OP_TO_VALUE

STRING_OPS = {"NOTIFY": (0,), "SEND_EMAIL": (0, 1)}   # posiciones de args que son cadenas


@dataclass
class IRInstr:
    op: str
    args: List[str] = field(default_factory=list)
    line: int = 0               # línea de origen en el código fuente

    def text(self):
        parts = []
        for i, a in enumerate(self.args):
            parts.append(json.dumps(a, ensure_ascii=False) if i in STRING_OPS.get(self.op, ()) else str(a))
        if self.op == "LABEL":
            return f"{self.args[0]}:"
        return " ".join([self.op] + parts)

    def to_dict(self):
        return {"op": self.op, "args": self.args, "line": self.line, "text": self.text()}


class Generator:
    def __init__(self):
        self.code, self._t, self._l = [], 0, 0

    def temp(self):
        self._t += 1
        return f"t{self._t}"

    def label(self):
        self._l += 1
        return f"L{self._l}"

    def emit(self, op, args, line):
        self.code.append(IRInstr(op, list(args), line))

    def gen(self, sem):
        for s in sem:
            self._gen_one(s)
        self.emit("HALT", [], 0)
        return self.code

    def _gen_one(self, s):
        ln, tipo = s["line"], s["tipo"]
        if tipo == "CONTROL_DISPOSITIVO":
            self.emit("SET_STATE", [s["dispositivo"], OP_TO_VALUE[s["operacion"]]], ln)
        elif tipo == "AJUSTE_VALOR":
            self.emit("SET_VALUE", [s["dispositivo"], s["valor"]], ln)
        elif tipo == "CONSULTA_ESTADO":
            t = self.temp()
            self.emit("GET_STATE", [t, s["dispositivo"]], ln)
            self.emit("PRINT_STATE", [t, s["dispositivo"]], ln)
        elif tipo == "LISTAR_DISPOSITIVOS":
            self.emit("LIST_DEVICES", [], ln)
        elif tipo == "NOTIFICACION":
            self.emit("NOTIFY", [s["mensaje"]], ln)
        elif tipo == "ENVIO_CORREO":
            self.emit("SEND_EMAIL", [s["destinatario"], s["mensaje"]], ln)
        elif tipo == "CONDICIONAL":
            c = s["condicion"]
            t1, t2, lab = self.temp(), self.temp(), self.label()
            self.emit("GET_STATE", [t1, c["dispositivo"]], ln)
            self.emit("COMPARE", [t2, t1, c["operador"], c["valor"]], ln)
            self.emit("JUMP_IF_FALSE", [t2, lab], ln)
            self._gen_one(s["accion"])
            self.emit("LABEL", [lab], ln)


def generate(sem):
    return Generator().gen(sem)
