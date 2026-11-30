"""Escenarios funcionales obligatorios (sección 16 del enunciado) + equivalencia de optimizaciones."""
import pytest
from app.db import Store
from app.mailer import MemoryMailer
from app.pipeline import process


def run(src, store, mailer, **kw):
    return process(src, store, mailer, **kw)


def state(store, ident):
    return store.get_device(ident)["estado"]


def test_encender_luz(store, mailer):
    r = run("ENCENDER luz_sala", store, mailer)
    assert r["ok"] and state(store, "luz_sala") == "ENCENDIDO"
    assert r["results"][0]["mensaje"] == "luz_sala encendida correctamente."


def test_apagar_luz(store, mailer):
    run("ENCENDER luz_sala", store, mailer)
    r = run("APAGAR luz_sala", store, mailer)
    assert r["ok"] and state(store, "luz_sala") == "APAGADO"


def test_activar_alarma(store, mailer):
    run("DESACTIVAR alarma1", store, mailer)
    run("ACTIVAR alarma1", store, mailer)
    assert state(store, "alarma1") == "ACTIVADA"


def test_desactivar_alarma(store, mailer):
    r = run("DESACTIVAR alarma1", store, mailer)
    assert r["ok"] and state(store, "alarma1") == "DESACTIVADA"


def test_consultar(store, mailer):
    r = run("CONSULTAR luz_cocina", store, mailer)
    assert r["ok"] and r["results"][0]["mensaje"] == "luz_cocina está ENCENDIDO."


def test_listar(store, mailer):
    r = run("LISTAR DISPOSITIVOS", store, mailer)
    msg = r["results"][0]["mensaje"]
    assert all(d in msg for d in ("luz_sala", "luz_cocina", "alarma1", "ventilador1", "puerta_principal", "temperatura"))


def test_abrir_y_cerrar_puerta(store, mailer):
    r = run("ABRIR puerta_principal", store, mailer)
    assert r["ok"] and state(store, "puerta_principal") == "ABIERTA"
    assert r["results"][0]["mensaje"] == "puerta_principal abierta correctamente."
    run("CERRAR puerta_principal", store, mailer)
    assert state(store, "puerta_principal") == "CERRADA"


def test_puerta_no_se_enciende(store, mailer):
    r = run("ENCENDER puerta_principal", store, mailer)
    assert "Operación incompatible" in r["errors"][0]["message"] and "ABRIR" in r["errors"][0]["message"]


def test_luz_no_se_abre(store, mailer):
    r = run("ABRIR luz_sala", store, mailer)
    assert r["errors"][0]["phase"] == "semántico" and state(store, "luz_sala") == "APAGADO"


def test_ajustar_sensor_y_consultar(store, mailer):
    r = run("AJUSTAR temperatura A 31.5\nCONSULTAR temperatura", store, mailer)
    assert r["ok"] and state(store, "temperatura") == "31.5"
    assert r["results"][1]["mensaje"] == "temperatura está 31.5 °C."


def test_ajustar_fuera_de_rango(store, mailer):
    r = run("AJUSTAR temperatura A 99", store, mailer)
    assert "fuera de rango" in r["errors"][0]["message"] and state(store, "temperatura") == "24"


def test_ajustar_dispositivo_que_no_es_sensor(store, mailer):
    r = run("AJUSTAR luz_sala A 5", store, mailer)
    assert "Operación incompatible" in r["errors"][0]["message"]


def test_condicional_sensor_verdadero(store, mailer):
    r = run("AJUSTAR temperatura A 35\nSI temperatura > 30 ENTONCES ENCENDER ventilador1", store, mailer)
    assert r["ok"] and state(store, "ventilador1") == "ENCENDIDO"


def test_condicional_sensor_falso(store, mailer):
    run("AJUSTAR temperatura A 25\nSI temperatura > 30 ENTONCES ENCENDER ventilador1", store, mailer)
    assert state(store, "ventilador1") == "APAGADO"


@pytest.mark.parametrize("op,val,esperado", [(">=", 30, True), ("<=", 30, True), ("<", 30, False),
                                             (">", 30, False), ("==", 30, True), ("!=", 30, False)])
def test_operadores_numericos(store, mailer, op, val, esperado):
    run(f"AJUSTAR temperatura A 30\nSI temperatura {op} {val} ENTONCES ENCENDER ventilador1", store, mailer)
    assert (state(store, "ventilador1") == "ENCENDIDO") is esperado


def test_condicional_puerta_y_alarma(store, mailer):
    run("ABRIR puerta_principal\nSI puerta_principal == ABIERTA ENTONCES NOTIFICAR \"Puerta abierta\"", store, mailer)
    assert store.list_notifications()[0]["message"] == "Puerta abierta"


def test_error_tipos_sensor_con_estado(store, mailer):
    r = run("SI temperatura == ENCENDIDO ENTONCES APAGAR luz_sala", store, mailer)
    assert "Error de tipos" in r["errors"][0]["message"] and "número" in r["errors"][0]["message"]


def test_error_tipos_orden_en_dispositivo_de_estados(store, mailer):
    r = run("SI luz_sala > 3 ENTONCES APAGAR luz_sala", store, mailer)
    assert "Error de tipos" in r["errors"][0]["message"]
    r = run("SI luz_sala > ENCENDIDO ENTONCES APAGAR luz_sala", store, mailer)
    assert "solo aplica a sensores numéricos" in r["errors"][0]["message"]


def test_error_sintactico_ajustar_sin_valor(store, mailer):
    r = run("AJUSTAR temperatura A", store, mailer)
    assert r["errors"][0]["phase"] == "sintáctico" and "valor numérico" in r["errors"][0]["message"]


def test_base_de_datos_con_catalogo_anterior_se_migra(tmp_path):
    import sqlite3
    path = str(tmp_path / "viejo.db")
    c = sqlite3.connect(path)
    c.executescript("CREATE TABLE devices (id TEXT PRIMARY KEY, tipo TEXT NOT NULL, estado TEXT NOT NULL);"
                    "INSERT INTO devices VALUES ('led1','LED','APAGADO');")
    c.commit(); c.close()
    assert "luz_sala" in {d["id"] for d in Store(path).list_devices()}


def test_error_semantico_dispositivo_inexistente(store, mailer):
    r = run("ENCENDER dispositivo99", store, mailer)
    assert not r["ok"] and r["errors"][0]["phase"] == "semántico" and "no existe" in r["errors"][0]["message"]


def test_error_operacion_incompatible(store, mailer):
    r = run("ENCENDER alarma1", store, mailer)
    assert r["errors"][0]["phase"] == "semántico" and "Operación incompatible" in r["errors"][0]["message"]
    assert state(store, "alarma1") == "ACTIVADA"          # no se ejecutó nada


def test_error_sintactico(store, mailer):
    r = run("ENCENDER", store, mailer)
    assert r["errors"][0]["phase"] == "sintáctico"


def test_error_lexico(store, mailer):
    r = run("ENCENDER luz_sala@", store, mailer)
    assert r["errors"][0]["phase"] == "léxico" and "'@'" in r["errors"][0]["message"]


def test_notificar(store, mailer):
    r = run('NOTIFICAR "Prueba"', store, mailer)
    assert r["ok"] and store.list_notifications()[0]["message"] == "Prueba"


def test_enviar_correo(store, mailer):
    r = run('ENVIAR CORREO A "usuario@ejemplo.com" MENSAJE "Hola, esta es una prueba"', store, mailer)
    assert r["ok"] and mailer.sent == [{"to": "usuario@ejemplo.com", "body": "Hola, esta es una prueba"}]


def test_correo_invalido(store, mailer):
    r = run('ENVIAR CORREO A "no-es-correo" MENSAJE "Hola"', store, mailer)
    assert not r["ok"] and "correo inválida" in r["errors"][0]["message"] and not mailer.sent


def test_correo_servicio_caido(store):
    r = run('ENVIAR CORREO A "a@b.com" MENSAJE "x"', store, MemoryMailer(fail=True))
    assert not r["ok"] and r["results"][0]["estado"] == "ERROR"


def test_condicional_verdadero(store, mailer):
    run("ENCENDER luz_sala", store, mailer)
    r = run("SI luz_sala == ENCENDIDO ENTONCES APAGAR luz_sala", store, mailer)
    assert r["ok"] and state(store, "luz_sala") == "APAGADO"


def test_condicional_falso(store, mailer):
    r = run("SI luz_sala == ENCENDIDO ENTONCES ENCENDER luz_cocina\nAPAGAR luz_cocina", store, mailer)
    assert state(store, "luz_cocina") == "APAGADO"       # luz_sala estaba APAGADO: no se ejecuta la acción


def test_condicional_notificar(store, mailer):
    run('SI alarma1 == ACTIVADA ENTONCES NOTIFICAR "Alarma activada"', store, mailer)
    assert store.list_notifications()[0]["message"] == "Alarma activada"


def test_condicional_error_de_tipos(store, mailer):
    r = run("SI luz_sala == ACTIVADA ENTONCES APAGAR luz_sala", store, mailer)
    assert "Error de tipos" in r["errors"][0]["message"]


def test_programa_secuencial(store, mailer):
    r = run("ENCENDER luz_sala\nENCENDER luz_cocina\nDESACTIVAR alarma1", store, mailer)
    assert r["ok"] and (state(store, "luz_sala"), state(store, "luz_cocina"), state(store, "alarma1")) == \
        ("ENCENDIDO", "ENCENDIDO", "DESACTIVADA")


def test_programa_con_error_no_ejecuta_nada(store, mailer):
    run("ENCENDER luz_sala\nENCENDER dispositivo99", store, mailer)
    assert state(store, "luz_sala") == "APAGADO"


def test_dry_run_no_modifica(store, mailer):
    r = run("ENCENDER luz_sala", store, mailer, execute=False)
    assert r["ok"] and state(store, "luz_sala") == "APAGADO"


def test_historial_persistente(store, mailer):
    run("ENCENDER luz_sala", store, mailer)
    run("ENCENDER", store, mailer)
    h = store.list_history()
    assert [x["ok"] for x in h] == [False, True]


# ---- las optimizaciones conservan el comportamiento observable ----
PROGRAMAS = [
    "ENCENDER luz_sala\nENCENDER luz_sala",
    "ENCENDER luz_sala\nAPAGAR luz_sala",
    "APAGAR luz_cocina\nENCENDER luz_cocina\nAPAGAR luz_cocina",
    "ENCENDER luz_sala\nCONSULTAR luz_sala\nAPAGAR luz_sala\nCONSULTAR luz_sala",
    "ENCENDER luz_sala\nNOTIFICAR \"x\"\nAPAGAR luz_sala",
    "ENCENDER luz_sala\nSI luz_sala == ENCENDIDO ENTONCES APAGAR luz_sala\nAPAGAR luz_sala",
    'ENCENDER ventilador1\nENVIAR CORREO A "a@b.com" MENSAJE "hola"\nENCENDER ventilador1\nLISTAR DISPOSITIVOS',
    "DESACTIVAR alarma1\nACTIVAR alarma1\nDESACTIVAR alarma1\nCONSULTAR alarma1",
    "ABRIR puerta_principal\nCERRAR puerta_principal\nABRIR puerta_principal",
    "ABRIR puerta_principal\nABRIR puerta_principal\nCONSULTAR puerta_principal",
    "AJUSTAR temperatura A 35\nSI temperatura > 30 ENTONCES ENCENDER ventilador1\nENCENDER ventilador1\nCONSULTAR temperatura",
    "AJUSTAR temperatura A 20\nAJUSTAR temperatura A 33\nSI temperatura >= 30 ENTONCES ABRIR puerta_principal\nCERRAR puerta_principal",
]


@pytest.mark.parametrize("src", PROGRAMAS)
def test_optimizacion_conserva_resultados(src):
    outs = []
    for opt in (False, True):
        st, ml = Store(":memory:"), MemoryMailer()
        r = process(src, st, ml, optimize=opt)
        observables = [x["mensaje"] for x in r["results"] if x["estado"] != "OMITIDA"
                       and "correctamente" not in x["mensaje"]]
        outs.append((st.list_devices(), observables, ml.sent, st.list_notifications()))
    base, optd = outs
    assert base[0] == optd[0] and base[1] == optd[1] and base[2] == optd[2]
    assert [n["message"] for n in base[3]] == [n["message"] for n in optd[3]]


def test_optimizacion_reduce_instrucciones(store, mailer):
    r = run("ENCENDER luz_sala\nENCENDER luz_sala\nAPAGAR luz_sala", store, mailer)
    assert len(r["ir_optimized"]) < len(r["ir"]) and len(r["optimizations"]) == 2
