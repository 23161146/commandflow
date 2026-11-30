from app.lexer import tokenize
from app.parser import parse
from app.ast_nodes import ControlCmd, IfStmt, EmailCmd, render_tree


def p(src):
    toks, lex = tokenize(src)
    assert not lex
    return parse(toks)


def test_instruccion_valida():
    prog, errs = p("APAGAR luz_sala")
    assert not errs and isinstance(prog.instructions[0], ControlCmd)


def test_falta_identificador():
    _, errs = p("ENCENDER")
    assert errs[0].message == "Se esperaba un identificador de dispositivo."


def test_comando_desconocido():
    _, errs = p("VOLAR luz_sala")
    assert "Se esperaba un comando" in errs[0].message


def test_tokens_sobrantes():
    _, errs = p("ENCENDER luz_sala luz_cocina")
    assert "fin de línea" in errs[0].message


def test_recuperacion_reporta_varios_errores():
    _, errs = p("ENCENDER\nAPAGAR luz_sala\nACTIVAR")
    assert [e.line for e in errs] == [1, 3]


def test_condicional_ast():
    prog, errs = p("SI luz_sala == ENCENDIDO ENTONCES APAGAR luz_sala")
    assert not errs and isinstance(prog.instructions[0], IfStmt)
    text = "\n".join(render_tree(prog.tree()))
    assert "SI" in text and "CONDICIÓN" in text and "APAGAR" in text


def test_condicional_incompleto():
    _, errs = p("SI luz_sala == ENCENDIDO APAGAR luz_sala")
    assert "ENTONCES" in errs[0].message


def test_correo():
    prog, errs = p('ENVIAR CORREO A "a@b.com" MENSAJE "Hola"')
    assert not errs
    e = prog.instructions[0]
    assert isinstance(e, EmailCmd) and e.to == "a@b.com" and e.message == "Hola"


def test_listar_requiere_dispositivos():
    _, errs = p("LISTAR")
    assert "DISPOSITIVOS" in errs[0].message


def test_ajustar_y_condicional_numerico():
    from app.ast_nodes import SetValueCmd
    prog, errs = p("AJUSTAR temperatura A 32\nSI temperatura > 30 ENTONCES ENCENDER ventilador1")
    assert not errs
    assert isinstance(prog.instructions[0], SetValueCmd) and prog.instructions[0].value == "32"
    cond = prog.instructions[1].condition
    assert (cond.operator, cond.value, cond.vtype) == (">", "30", "NUMBER")


def test_abrir_cerrar():
    prog, errs = p("ABRIR puerta_principal\nCERRAR puerta_principal")
    assert not errs and [i.op for i in prog.instructions] == ["ABRIR", "CERRAR"]


def test_condicional_sin_valor():
    _, errs = p("SI temperatura > ENTONCES APAGAR ventilador1")
    assert "Se esperaba un estado" in errs[0].message
