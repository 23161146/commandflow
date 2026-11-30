"""Análisis sintáctico: descenso recursivo (LL(1)) con recuperación por línea.

Gramática (EBNF):

  programa     = { SALTO } , instruccion , { SALTO , { SALTO } , instruccion } ;
  instruccion  = accion | condicional ;
  accion       = control | ajustar | listar | notificar | correo ;
  control      = ( "ENCENDER" | "APAGAR" | "ABRIR" | "CERRAR" | "ACTIVAR" | "DESACTIVAR" | "CONSULTAR" ) , IDENT ;
  ajustar      = "AJUSTAR" , IDENT , "A" , NUMBER ;
  listar       = "LISTAR" , "DISPOSITIVOS" ;
  notificar    = "NOTIFICAR" , STRING ;
  correo       = "ENVIAR" , "CORREO" , "A" , STRING , "MENSAJE" , STRING ;
  condicional  = "SI" , IDENT , operador , ( ESTADO | NUMBER ) , "ENTONCES" , accion ;
  operador     = "==" | "!=" | ">" | "<" | ">=" | "<=" ;
"""
from .errors import CompileError
from .ast_nodes import (Program, ControlCmd, SetValueCmd, ListCmd, NotifyCmd, EmailCmd,
                        Condition, IfStmt)

CONTROL_OPS = ("ENCENDER", "APAGAR", "ABRIR", "CERRAR", "ACTIVAR", "DESACTIVAR", "CONSULTAR")
COMPARE_TOKENS = ("EQ", "NEQ", "GT", "LT", "GTE", "LTE")
COMMANDS_TXT = ("ENCENDER, APAGAR, ABRIR, CERRAR, ACTIVAR, DESACTIVAR, AJUSTAR, CONSULTAR, "
                "LISTAR, NOTIFICAR, ENVIAR o SI")


class _ParseError(Exception):
    def __init__(self, message, tok):
        self.message, self.tok = message, tok


def _found(tok):
    if tok.type in ("NEWLINE", "EOF"):
        return "fin de línea"
    if tok.type == "STRING":
        return f'la cadena "{tok.value}"'
    return f"'{tok.value}'"


class Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.pos = 0
        self.errors = []

    # ---------- utilidades ----------
    @property
    def cur(self):
        return self.toks[self.pos]

    def _advance(self):
        t = self.cur
        if t.type != "EOF":
            self.pos += 1
        return t

    def _expect(self, ttype, what):
        """what = descripción de lo esperado, p. ej. 'un identificador de dispositivo'."""
        if self.cur.type != ttype:
            tail = "." if self.cur.type in ("NEWLINE", "EOF") else f", se encontró {_found(self.cur)}."
            raise _ParseError(f"Se esperaba {what}{tail}", self.cur)
        return self._advance()

    def _sync(self):
        while self.cur.type not in ("NEWLINE", "EOF"):
            self.pos += 1

    # ---------- producciones ----------
    def parse(self):
        instrs = []
        while True:
            while self.cur.type == "NEWLINE":
                self._advance()
            if self.cur.type == "EOF":
                break
            try:
                instrs.append(self.instruccion())
                if self.cur.type not in ("NEWLINE", "EOF"):
                    raise _ParseError(
                        f"Se esperaba fin de línea después de la instrucción, se encontró {_found(self.cur)}.",
                        self.cur)
            except _ParseError as e:
                self.errors.append(CompileError("sintáctico", e.message, e.tok.line, e.tok.col))
                self._sync()
        return Program(instrs), self.errors

    def instruccion(self):
        if self.cur.type == "SI":
            return self.condicional()
        return self.accion()

    def accion(self):
        t = self.cur
        if t.type in CONTROL_OPS:
            self._advance()
            dev = self._expect("IDENT", "un identificador de dispositivo")
            return ControlCmd(t.type, dev.value, t.line)
        if t.type == "AJUSTAR":
            self._advance()
            dev = self._expect("IDENT", "un identificador de dispositivo")
            self._expect("A", "la palabra A")
            val = self._expect("NUMBER", "un valor numérico")
            return SetValueCmd(dev.value, val.value, t.line)
        if t.type == "LISTAR":
            self._advance()
            self._expect("DISPOSITIVOS", "la palabra DISPOSITIVOS")
            return ListCmd(t.line)
        if t.type == "NOTIFICAR":
            self._advance()
            msg = self._expect("STRING", "un mensaje entre comillas")
            return NotifyCmd(msg.value, t.line)
        if t.type == "ENVIAR":
            self._advance()
            self._expect("CORREO", "la palabra CORREO")
            self._expect("A", "la palabra A")
            to = self._expect("STRING", "el destinatario entre comillas")
            self._expect("MENSAJE", "la palabra MENSAJE")
            msg = self._expect("STRING", "el texto del mensaje entre comillas")
            return EmailCmd(to.value, msg.value, t.line)
        raise _ParseError(f"Se esperaba un comando ({COMMANDS_TXT}), se encontró {_found(t)}.", t)

    def condicional(self):
        t = self._advance()                                   # SI
        dev = self._expect("IDENT", "un identificador de dispositivo")
        if self.cur.type not in COMPARE_TOKENS:
            raise _ParseError(f"Se esperaba un operador (==, !=, >, <, >= o <=), se encontró {_found(self.cur)}.", self.cur)
        op = self._advance()
        if self.cur.type not in ("ESTADO", "NUMBER"):
            tail = "." if self.cur.type in ("NEWLINE", "EOF") else f", se encontró {_found(self.cur)}."
            raise _ParseError("Se esperaba un estado (ENCENDIDO, APAGADO, ABIERTA, CERRADA, ACTIVADA o "
                              f"DESACTIVADA) o un número{tail}", self.cur)
        val = self._advance()
        self._expect("ENTONCES", "la palabra ENTONCES")
        act = self.accion()
        return IfStmt(Condition(dev.value, op.value, val.value, val.type, t.line), act, t.line)


def parse(tokens):
    return Parser(tokens).parse()
