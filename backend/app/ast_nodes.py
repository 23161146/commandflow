"""Nodos del árbol sintáctico abstracto (AST)."""
from dataclasses import dataclass
from typing import List, Any


def _leaf(text):
    return (text, [])


@dataclass
class ControlCmd:          # ENCENDER | APAGAR | ABRIR | CERRAR | ACTIVAR | DESACTIVAR | CONSULTAR  <id>
    op: str
    device: str
    line: int = 0

    def tree(self):
        return (self.op, [_leaf(self.device)])


@dataclass
class SetValueCmd:         # AJUSTAR <id> A <número>   (fija la lectura de un sensor simulado)
    device: str
    value: str
    line: int = 0

    def tree(self):
        return ("AJUSTAR", [_leaf(self.device), _leaf(self.value)])


@dataclass
class ListCmd:             # LISTAR DISPOSITIVOS
    line: int = 0

    def tree(self):
        return ("LISTAR", [_leaf("DISPOSITIVOS")])


@dataclass
class NotifyCmd:           # NOTIFICAR "mensaje"
    message: str
    line: int = 0

    def tree(self):
        return ("NOTIFICAR", [_leaf(f'"{self.message}"')])


@dataclass
class EmailCmd:            # ENVIAR CORREO A "x" MENSAJE "y"
    to: str
    message: str
    line: int = 0

    def tree(self):
        return ("ENVIAR_CORREO", [("DESTINATARIO", [_leaf(f'"{self.to}"')]),
                                  ("MENSAJE", [_leaf(f'"{self.message}"')])])


@dataclass
class Condition:           # <id> (==|!=|>|<|>=|<=) (<ESTADO> | <número>)
    device: str
    operator: str
    value: str
    vtype: str = "ESTADO"      # "ESTADO" o "NUMBER": tipo del operando derecho
    line: int = 0

    def tree(self):
        return (self.operator, [_leaf(self.device), _leaf(self.value)])


@dataclass
class IfStmt:              # SI cond ENTONCES accion
    condition: Condition
    action: Any
    line: int = 0

    def tree(self):
        return ("SI", [("CONDICIÓN", [self.condition.tree()]),
                       ("ACCIÓN", [self.action.tree()])])


@dataclass
class Program:
    instructions: List[Any]
    line: int = 1

    def tree(self):
        return ("PROGRAMA", [i.tree() for i in self.instructions])


def tree_to_dict(t):
    label, kids = t
    return {"label": label, "children": [tree_to_dict(k) for k in kids]}


def render_tree(t, prefix="", last=True, root=True):
    label, kids = t
    if root:
        lines = [label]
        child_prefix = ""
    else:
        lines = [prefix + ("└── " if last else "├── ") + label]
        child_prefix = prefix + ("    " if last else "│   ")
    for idx, k in enumerate(kids):
        lines += render_tree(k, child_prefix, idx == len(kids) - 1, False)
    return lines
