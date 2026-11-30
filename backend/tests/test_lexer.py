from app.lexer import tokenize


def types(src):
    toks, errs = tokenize(src)
    return [t.type for t in toks if t.type not in ("NEWLINE", "EOF")], errs


def test_tokens_basicos():
    ts, errs = types("ENCENDER luz_sala")
    assert ts == ["ENCENDER", "IDENT"] and not errs


def test_error_lexico_arroba():
    _, errs = tokenize("ENCENDER luz_sala@")
    assert len(errs) == 1
    assert errs[0].message == "Carácter '@' no reconocido."
    assert (errs[0].line, errs[0].col) == (1, 18)


def test_cadenas_y_operadores():
    ts, errs = types('SI luz_sala == ENCENDIDO ENTONCES NOTIFICAR "hola"')
    assert ts == ["SI", "IDENT", "EQ", "ESTADO", "ENTONCES", "NOTIFICAR", "STRING"] and not errs


def test_cadena_sin_cerrar():
    _, errs = tokenize('NOTIFICAR "hola')
    assert "sin cerrar" in errs[0].message


def test_varios_errores_en_una_pasada():
    _, errs = tokenize("ENCENDER luz_sala@\nAPAGAR luz_cocina$")
    assert [e.line for e in errs] == [1, 2]


def test_comentarios_y_lineas_vacias():
    ts, errs = types("# comentario\n\nAPAGAR luz_sala  # fin")
    assert ts == ["APAGAR", "IDENT"] and not errs


def test_palabras_reservadas_sin_distinguir_mayusculas():
    ts, _ = types("encender luz_sala")
    assert ts == ["ENCENDER", "IDENT"]


def test_operadores_de_comparacion_y_numeros():
    ts, errs = types("SI temperatura >= 30.5 ENTONCES ENCENDER ventilador1")
    assert ts == ["SI", "IDENT", "GTE", "NUMBER", "ENTONCES", "ENCENDER", "IDENT"] and not errs
    for src, tipo in ((">", "GT"), ("<", "LT"), ("<=", "LTE"), ("==", "EQ"), ("!=", "NEQ")):
        assert types(f"SI t {src} 1 ENTONCES APAGAR x")[0][2] == tipo


def test_numero_negativo_y_nuevas_palabras():
    toks, errs = tokenize("AJUSTAR temperatura A -5\nABRIR puerta1\nCERRAR puerta1")
    assert not errs and [t.value for t in toks if t.type == "NUMBER"] == ["-5"]
    assert [t.type for t in toks if t.type in ("AJUSTAR", "ABRIR", "CERRAR")] == ["AJUSTAR", "ABRIR", "CERRAR"]


def test_estados_nuevos():
    ts, _ = types("SI puerta1 == abierta ENTONCES NOTIFICAR \"x\"")
    assert ts[3] == "ESTADO"
