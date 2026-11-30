"""Optimizador del código intermedio (peephole sobre bloques básicos).

Un bloque básico termina en LABEL, JUMP_IF_FALSE o HALT; no se optimiza a
través de ellos (el flujo de control los hace no lineales).

Regla 1 - Eliminación de instrucciones redundantes:
    SET_STATE d V  cuando la última escritura a d en el bloque ya fue V.
    Válida porque SET_STATE es una asignación idempotente: repetirla no cambia
    el estado ni produce efecto observable.

Regla 2 - Eliminación de asignaciones sobrescritas:
    SET_STATE d V1 ... SET_STATE d V2  (V1 != V2) sin que d sea OBSERVADO entre ambas.
    Observadores de d: GET_STATE d, PRINT_STATE d. Observadores globales:
    LIST_DEVICES, NOTIFY, SEND_EMAIL (se tratan como barrera por conservadurismo:
    pueden ocurrir en un momento relevante y/o tener efectos externos).
    El estado transitorio V1 nunca se lee, por lo que quitarlo conserva el
    comportamiento observable.

SET_VALUE (lectura de un sensor) no se optimiza: solo invalida lo que se sabe de ese
dispositivo, por conservadurismo.

Nunca se elimina ni reordena SEND_EMAIL, NOTIFY, LIST_DEVICES, PRINT_STATE ni GET_STATE.
"""
from .ir import IRInstr

BOUNDARY = {"LABEL", "JUMP_IF_FALSE", "HALT"}
GLOBAL_OBSERVERS = {"LIST_DEVICES", "NOTIFY", "SEND_EMAIL"}


def optimize(code):
    removed = {}                 # índice -> dict con regla y motivo
    known, pending = {}, {}      # known: dev->valor conocido; pending: dev->(índice, valor) sin observar

    for i, ins in enumerate(code):
        op = ins.op
        if op in BOUNDARY:
            known.clear(); pending.clear()
        elif op == "SET_STATE":
            dev, val = ins.args
            if known.get(dev) == val:
                removed[i] = {"rule": "R1 instrucción redundante", "line": ins.line,
                              "instr": ins.text(),
                              "reason": f"'{dev}' ya estaba en {val} dentro del mismo bloque (SET_STATE es idempotente)."}
                continue
            if dev in pending:
                j, _ = pending[dev]
                removed[j] = {"rule": "R2 asignación sobrescrita", "line": code[j].line,
                              "instr": code[j].text(),
                              "reason": f"el valor de '{dev}' se sobrescribe con {val} (línea {ins.line}) sin ser leído entre ambas."}
            pending[dev] = (i, val)
            known[dev] = val
        elif op == "SET_VALUE":
            known.pop(ins.args[0], None); pending.pop(ins.args[0], None)
        elif op in ("GET_STATE", "PRINT_STATE"):
            pending.pop(ins.args[1], None)      # ambos llevan (t, dispositivo)
        elif op in GLOBAL_OBSERVERS:
            pending.clear()

    optimized = [ins for i, ins in enumerate(code) if i not in removed]
    report = [removed[k] for k in sorted(removed)]
    return optimized, report
