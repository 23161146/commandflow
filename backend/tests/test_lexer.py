from app.lexer import tokenize


def types(src):
    toks, errs = tokenize(src)
    return [t.type for t in toks if t.type not in ("NEWLINE", "EOF")], errs


def test_tokens_basicos():
    ts, errs = types("ENCENDER led1")
    assert ts == ["ENCENDER", "IDENT"] and not errs


def test_error_lexico_arroba():
    _, errs = tokenize("ENCENDER led1@")
    assert len(errs) == 1
    assert errs[0].message == "Carácter '@' no reconocido."
    assert (errs[0].line, errs[0].col) == (1, 14)


def test_cadenas_y_operadores():
    ts, errs = types('SI led1 == ENCENDIDO ENTONCES NOTIFICAR "hola"')
    assert ts == ["SI", "IDENT", "EQ", "ESTADO", "ENTONCES", "NOTIFICAR", "STRING"] and not errs


def test_cadena_sin_cerrar():
    _, errs = tokenize('NOTIFICAR "hola')
    assert "sin cerrar" in errs[0].message


def test_varios_errores_en_una_pasada():
    _, errs = tokenize("ENCENDER led1@\nAPAGAR led2$")
    assert [e.line for e in errs] == [1, 2]


def test_comentarios_y_lineas_vacias():
    ts, errs = types("# comentario\n\nAPAGAR led1  # fin")
    assert ts == ["APAGAR", "IDENT"] and not errs


def test_palabras_reservadas_sin_distinguir_mayusculas():
    ts, _ = types("encender led1")
    assert ts == ["ENCENDER", "IDENT"]
