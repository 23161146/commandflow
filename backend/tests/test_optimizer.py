from app.ir import IRInstr
from app.optimizer import optimize


def ir(*items):
    return [IRInstr(op, list(args), i + 1) for i, (op, *args) in enumerate(items)]


def ops(code):
    return [i.text() for i in code]


def test_r1_redundante():
    out, rep = optimize(ir(("SET_STATE", "led1", "ON"), ("SET_STATE", "led1", "ON"), ("HALT",)))
    assert ops(out) == ["SET_STATE led1 ON", "HALT"] and rep[0]["rule"].startswith("R1")


def test_r2_sobrescrita():
    out, rep = optimize(ir(("SET_STATE", "led1", "ON"), ("SET_STATE", "led1", "OFF"), ("HALT",)))
    assert ops(out) == ["SET_STATE led1 OFF", "HALT"] and rep[0]["rule"].startswith("R2")


def test_no_elimina_si_hay_lectura_intermedia():
    code = ir(("SET_STATE", "led1", "ON"), ("GET_STATE", "t1", "led1"), ("SET_STATE", "led1", "OFF"))
    out, rep = optimize(code)
    assert len(out) == 3 and not rep


def test_no_elimina_a_traves_de_notify_ni_email():
    code = ir(("SET_STATE", "led1", "ON"), ("NOTIFY", "x"), ("SET_STATE", "led1", "OFF"))
    out, rep = optimize(code)
    assert len(out) == 3 and not rep


def test_send_email_nunca_se_elimina():
    code = ir(("SEND_EMAIL", "a@b.com", "hi"), ("SEND_EMAIL", "a@b.com", "hi"))
    out, rep = optimize(code)
    assert len(out) == 2 and not rep


def test_no_optimiza_a_traves_de_bloques():
    code = ir(("SET_STATE", "led1", "ON"), ("JUMP_IF_FALSE", "t1", "L1"),
              ("SET_STATE", "led1", "OFF"), ("LABEL", "L1"))
    out, rep = optimize(code)
    assert len(out) == 4 and not rep


def test_dispositivos_distintos_no_interfieren():
    code = ir(("SET_STATE", "led1", "ON"), ("SET_STATE", "led2", "OFF"), ("SET_STATE", "led1", "OFF"))
    out, rep = optimize(code)
    assert ops(out) == ["SET_STATE led2 OFF", "SET_STATE led1 OFF"]
