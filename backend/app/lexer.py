"""Análisis léxico (autómata finito implementado a mano).

Reconoce: palabras reservadas, estados, identificadores, cadenas ("..." o '...'),
operadores (==, !=, >, <, >=, <=), números (enteros y decimales) y saltos de línea. Los comentarios empiezan con '#'.
Cualquier otro carácter produce un error léxico; el análisis continúa para
reportar todos los errores de una sola pasada.
"""
from dataclasses import dataclass
from .errors import CompileError

KEYWORDS = {
    "ENCENDER", "APAGAR", "ABRIR", "CERRAR", "ACTIVAR", "DESACTIVAR", "AJUSTAR", "CONSULTAR", "LISTAR",
    "DISPOSITIVOS", "NOTIFICAR", "ENVIAR", "CORREO", "A", "MENSAJE",
    "SI", "ENTONCES",
}
STATES = {"ENCENDIDO", "APAGADO", "ABIERTA", "CERRADA", "ACTIVADA", "DESACTIVADA"}


@dataclass
class Token:
    type: str
    value: str
    line: int
    col: int

    def to_dict(self):
        return {"type": self.type, "value": self.value, "line": self.line, "col": self.col}


def _is_ident_start(c):
    return c.isalpha() or c == "_"


def _is_ident_part(c):
    return c.isalnum() or c == "_"


def tokenize(source: str):
    """Devuelve (tokens, errores)."""
    tokens, errors = [], []
    lines = source.replace("\r\n", "\n").split("\n")
    for ln, text in enumerate(lines, start=1):
        i, n = 0, len(text)
        emitted = False
        while i < n:
            c = text[i]
            col = i + 1
            if c in " \t":
                i += 1
            elif c == "#":
                break                                    # comentario hasta fin de línea
            elif _is_ident_start(c):                      # estado: IDENT / palabra reservada
                j = i
                while j < n and _is_ident_part(text[j]):
                    j += 1
                word = text[i:j]
                up = word.upper()
                if up in KEYWORDS:
                    tokens.append(Token(up, word, ln, col))
                elif up in STATES:
                    tokens.append(Token("ESTADO", up, ln, col))
                else:
                    tokens.append(Token("IDENT", word, ln, col))
                emitted, i = True, j
            elif c.isdigit() or (c == "-" and i + 1 < n and text[i + 1].isdigit()):   # estado: NUMERO
                j = i + 1 if c == "-" else i
                while j < n and text[j].isdigit():
                    j += 1
                if j + 1 < n and text[j] == "." and text[j + 1].isdigit():             # parte decimal
                    j += 1
                    while j < n and text[j].isdigit():
                        j += 1
                if j < n and _is_ident_start(text[j]):    # "9abc": no es ni número ni ident
                    errors.append(CompileError("léxico", f"Identificador mal formado '{text[i:j+1]}…': no puede iniciar con dígito.", ln, col))
                    while j < n and _is_ident_part(text[j]):
                        j += 1
                else:
                    tokens.append(Token("NUMBER", text[i:j], ln, col))
                emitted, i = True, j
            elif c in "\"'":                              # estado: CADENA
                j = text.find(c, i + 1)
                if j == -1:
                    errors.append(CompileError("léxico", "Cadena sin cerrar: falta la comilla de cierre.", ln, col))
                    i = n
                else:
                    tokens.append(Token("STRING", text[i + 1:j], ln, col))
                    i = j + 1
                emitted = True
            elif c == "=" and text[i:i + 2] == "==":
                tokens.append(Token("EQ", "==", ln, col)); emitted, i = True, i + 2
            elif c == "!" and text[i:i + 2] == "!=":
                tokens.append(Token("NEQ", "!=", ln, col)); emitted, i = True, i + 2
            elif c == ">" and text[i:i + 2] == ">=":
                tokens.append(Token("GTE", ">=", ln, col)); emitted, i = True, i + 2
            elif c == "<" and text[i:i + 2] == "<=":
                tokens.append(Token("LTE", "<=", ln, col)); emitted, i = True, i + 2
            elif c == ">":
                tokens.append(Token("GT", ">", ln, col)); emitted, i = True, i + 1
            elif c == "<":
                tokens.append(Token("LT", "<", ln, col)); emitted, i = True, i + 1
            else:
                errors.append(CompileError("léxico", f"Carácter '{c}' no reconocido.", ln, col))
                emitted, i = True, i + 1
        if emitted:
            tokens.append(Token("NEWLINE", "\\n", ln, n + 1))
    tokens.append(Token("EOF", "", len(lines), 0))
    return tokens, errors
