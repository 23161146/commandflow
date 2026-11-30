from app.ir import IRInstr
from app.optimizer import optimize


def ir(*items):
    return [IRInstr(op, list(args), i + 1) for i, (op, *args) in enumerate(items)]


def ops(code):
    return [i.text() for i in code]


def test_r1_redundante():
    out, rep = optimize(ir(("SET_STATE", "luz_sala", "ON"), ("SET_STATE", "luz_sala", "ON"), ("HALT",)))
    assert ops(out) == ["SET_STATE luz_sala ON", "HALT"] and rep[0]["rule"].startswith("R1")


def test_r2_sobrescrita():
    out, rep = optimize(ir(("SET_STATE", "luz_sala", "ON"), ("SET_STATE", "luz_sala", "OFF"), ("HALT",)))
    assert ops(out) == ["SET_STATE luz_sala OFF", "HALT"] and rep[0]["rule"].startswith("R2")


def test_no_elimina_si_hay_lectura_intermedia():
    code = ir(("SET_STATE", "luz_sala", "ON"), ("GET_STATE", "t1", "luz_sala"), ("SET_STATE", "luz_sala", "OFF"))
    out, rep = optimize(code)
    assert len(out) == 3 and not rep


def test_no_elimina_a_traves_de_notify_ni_email():
    code = ir(("SET_STATE", "luz_sala", "ON"), ("NOTIFY", "x"), ("SET_STATE", "luz_sala", "OFF"))
    out, rep = optimize(code)
    assert len(out) == 3 and not rep


def test_send_email_nunca_se_elimina():
    code = ir(("SEND_EMAIL", "a@b.com", "hi"), ("SEND_EMAIL", "a@b.com", "hi"))
    out, rep = optimize(code)
    assert len(out) == 2 and not rep


def test_no_optimiza_a_traves_de_bloques():
    code = ir(("SET_STATE", "luz_sala", "ON"), ("JUMP_IF_FALSE", "t1", "L1"),
              ("SET_STATE", "luz_sala", "OFF"), ("LABEL", "L1"))
    out, rep = optimize(code)
    assert len(out) == 4 and not rep


def test_dispositivos_distintos_no_interfieren():
    code = ir(("SET_STATE", "luz_sala", "ON"), ("SET_STATE", "luz_cocina", "OFF"), ("SET_STATE", "luz_sala", "OFF"))
    out, rep = optimize(code)
    assert ops(out) == ["SET_STATE luz_cocina OFF", "SET_STATE luz_sala OFF"]


def test_set_value_no_se_optimiza_pero_invalida_lo_conocido():
    code = ir(("SET_STATE", "ventilador1", "ON"), ("SET_VALUE", "temperatura", "30"),
              ("SET_VALUE", "temperatura", "35"), ("SET_STATE", "ventilador1", "OFF"))
    out, rep = optimize(code)
    assert len(out) == 3 and [r["rule"][:2] for r in rep] == ["R2"]     # solo el ON sobrescrito del ventilador
