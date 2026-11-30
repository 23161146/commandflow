from app.lexer import tokenize
from app.parser import parse
from app.ast_nodes import ControlCmd, IfStmt, EmailCmd, render_tree


def p(src):
    toks, lex = tokenize(src)
    assert not lex
    return parse(toks)


def test_instruccion_valida():
    prog, errs = p("APAGAR led1")
    assert not errs and isinstance(prog.instructions[0], ControlCmd)


def test_falta_identificador():
    _, errs = p("ENCENDER")
    assert errs[0].message == "Se esperaba un identificador de dispositivo."


def test_comando_desconocido():
    _, errs = p("VOLAR led1")
    assert "Se esperaba un comando" in errs[0].message


def test_tokens_sobrantes():
    _, errs = p("ENCENDER led1 led2")
    assert "fin de línea" in errs[0].message


def test_recuperacion_reporta_varios_errores():
    _, errs = p("ENCENDER\nAPAGAR led1\nACTIVAR")
    assert [e.line for e in errs] == [1, 3]


def test_condicional_ast():
    prog, errs = p("SI led1 == ENCENDIDO ENTONCES APAGAR led1")
    assert not errs and isinstance(prog.instructions[0], IfStmt)
    text = "\n".join(render_tree(prog.tree()))
    assert "SI" in text and "CONDICIÓN" in text and "APAGAR" in text


def test_condicional_incompleto():
    _, errs = p("SI led1 == ENCENDIDO APAGAR led1")
    assert "ENTONCES" in errs[0].message


def test_correo():
    prog, errs = p('ENVIAR CORREO A "a@b.com" MENSAJE "Hola"')
    assert not errs
    e = prog.instructions[0]
    assert isinstance(e, EmailCmd) and e.to == "a@b.com" and e.message == "Hola"


def test_listar_requiere_dispositivos():
    _, errs = p("LISTAR")
    assert "DISPOSITIVOS" in errs[0].message
