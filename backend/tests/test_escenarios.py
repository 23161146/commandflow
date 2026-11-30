"""Escenarios funcionales obligatorios (sección 16 del enunciado) + equivalencia de optimizaciones."""
import pytest
from app.db import Store
from app.mailer import MemoryMailer
from app.pipeline import process


def run(src, store, mailer, **kw):
    return process(src, store, mailer, **kw)


def state(store, ident):
    return store.get_device(ident)["estado"]


def test_encender_led(store, mailer):
    r = run("ENCENDER led1", store, mailer)
    assert r["ok"] and state(store, "led1") == "ENCENDIDO"
    assert r["results"][0]["mensaje"] == "led1 encendido correctamente."


def test_apagar_led(store, mailer):
    run("ENCENDER led1", store, mailer)
    r = run("APAGAR led1", store, mailer)
    assert r["ok"] and state(store, "led1") == "APAGADO"


def test_activar_alarma(store, mailer):
    run("DESACTIVAR alarma1", store, mailer)
    run("ACTIVAR alarma1", store, mailer)
    assert state(store, "alarma1") == "ACTIVADA"


def test_desactivar_alarma(store, mailer):
    r = run("DESACTIVAR alarma1", store, mailer)
    assert r["ok"] and state(store, "alarma1") == "DESACTIVADA"


def test_consultar(store, mailer):
    r = run("CONSULTAR led2", store, mailer)
    assert r["ok"] and r["results"][0]["mensaje"] == "led2 está ENCENDIDO."


def test_listar(store, mailer):
    r = run("LISTAR DISPOSITIVOS", store, mailer)
    msg = r["results"][0]["mensaje"]
    assert all(d in msg for d in ("led1", "led2", "alarma1", "ventilador1"))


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
    r = run("ENCENDER led1@", store, mailer)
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
    run("ENCENDER led1", store, mailer)
    r = run("SI led1 == ENCENDIDO ENTONCES APAGAR led1", store, mailer)
    assert r["ok"] and state(store, "led1") == "APAGADO"


def test_condicional_falso(store, mailer):
    r = run("SI led1 == ENCENDIDO ENTONCES ENCENDER led2\nAPAGAR led2", store, mailer)
    assert state(store, "led2") == "APAGADO"       # led1 estaba APAGADO: no se ejecuta la acción


def test_condicional_notificar(store, mailer):
    run('SI alarma1 == ACTIVADA ENTONCES NOTIFICAR "Alarma activada"', store, mailer)
    assert store.list_notifications()[0]["message"] == "Alarma activada"


def test_condicional_error_de_tipos(store, mailer):
    r = run("SI led1 == ACTIVADA ENTONCES APAGAR led1", store, mailer)
    assert "Error de tipos" in r["errors"][0]["message"]


def test_programa_secuencial(store, mailer):
    r = run("ENCENDER led1\nENCENDER led2\nDESACTIVAR alarma1", store, mailer)
    assert r["ok"] and (state(store, "led1"), state(store, "led2"), state(store, "alarma1")) == \
        ("ENCENDIDO", "ENCENDIDO", "DESACTIVADA")


def test_programa_con_error_no_ejecuta_nada(store, mailer):
    run("ENCENDER led1\nENCENDER dispositivo99", store, mailer)
    assert state(store, "led1") == "APAGADO"


def test_dry_run_no_modifica(store, mailer):
    r = run("ENCENDER led1", store, mailer, execute=False)
    assert r["ok"] and state(store, "led1") == "APAGADO"


def test_historial_persistente(store, mailer):
    run("ENCENDER led1", store, mailer)
    run("ENCENDER", store, mailer)
    h = store.list_history()
    assert [x["ok"] for x in h] == [False, True]


# ---- las optimizaciones conservan el comportamiento observable ----
PROGRAMAS = [
    "ENCENDER led1\nENCENDER led1",
    "ENCENDER led1\nAPAGAR led1",
    "APAGAR led2\nENCENDER led2\nAPAGAR led2",
    "ENCENDER led1\nCONSULTAR led1\nAPAGAR led1\nCONSULTAR led1",
    "ENCENDER led1\nNOTIFICAR \"x\"\nAPAGAR led1",
    "ENCENDER led1\nSI led1 == ENCENDIDO ENTONCES APAGAR led1\nAPAGAR led1",
    'ENCENDER ventilador1\nENVIAR CORREO A "a@b.com" MENSAJE "hola"\nENCENDER ventilador1\nLISTAR DISPOSITIVOS',
    "DESACTIVAR alarma1\nACTIVAR alarma1\nDESACTIVAR alarma1\nCONSULTAR alarma1",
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
    r = run("ENCENDER led1\nENCENDER led1\nAPAGAR led1", store, mailer)
    assert len(r["ir_optimized"]) < len(r["ir"]) and len(r["optimizations"]) == 2
