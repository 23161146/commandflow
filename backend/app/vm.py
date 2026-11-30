"""Máquina virtual: ejecuta el IR sobre los dispositivos simulados y servicios."""
from .catalog import TYPE_CATALOG, fmt_number

MAX_STEPS = 10_000
ORDER = {">": lambda a, b: a > b, "<": lambda a, b: a < b,
         ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b}


class VMError(Exception):
    pass


def _is_number(x):
    try:
        float(x)
        return True
    except (TypeError, ValueError):
        return False


class VM:
    def __init__(self, store, mailer):
        self.store, self.mailer = store, mailer
        self.regs = {}
        self.results = []      # salida por instrucción de usuario
        self.trace = []        # instrucciones IR ejecutadas (para depurar/mostrar)

    def _out(self, line, ok, msg):
        self.results.append({"line": line, "estado": "EXITOSA" if ok else "ERROR", "mensaje": msg})

    def run(self, code):
        labels = {ins.args[0]: i for i, ins in enumerate(code) if ins.op == "LABEL"}
        pc, steps = 0, 0
        while pc < len(code):
            steps += 1
            if steps > MAX_STEPS:
                self._out(0, False, "Ejecución detenida: se excedió el límite de pasos.")
                break
            ins = code[pc]
            self.trace.append(ins.text())
            pc += 1
            op, a = ins.op, ins.args
            try:
                if op == "SET_STATE":
                    self._set_state(ins)
                elif op == "SET_VALUE":
                    self._set_value(ins)
                elif op == "GET_STATE":
                    self.regs[a[0]] = self._device(a[1])["estado"]
                elif op == "PRINT_STATE":
                    unit = TYPE_CATALOG[self._device(a[1])["tipo"]].unit
                    self._out(ins.line, True, f"{a[1]} está {self.regs[a[0]]}{' ' + unit if unit else ''}.")
                elif op == "COMPARE":
                    self.regs[a[0]] = self._compare(self.regs[a[1]], a[2], a[3])
                elif op == "JUMP_IF_FALSE":
                    if not self.regs[a[0]]:
                        pc = labels[a[1]]
                elif op == "LIST_DEVICES":
                    lst = ", ".join(self._describe(d) for d in self.store.list_devices())
                    self._out(ins.line, True, f"Dispositivos -> {lst}")
                elif op == "NOTIFY":
                    self.store.add_notification(a[0])
                    self._out(ins.line, True, f"Notificación registrada: {a[0]}")
                elif op == "SEND_EMAIL":
                    self._send_email(ins)
                elif op == "HALT":
                    break
                # LABEL: no-op
            except VMError as e:
                self._out(ins.line, False, str(e))
                break
        return self.results

    @staticmethod
    def _describe(d):
        unit = TYPE_CATALOG[d["tipo"]].unit
        return f"{d['id']} ({d['tipo']}): {d['estado']}{' ' + unit if unit else ''}"

    @staticmethod
    def _compare(left, operator, right):
        """Igualdad textual para estados; comparación numérica para sensores."""
        if operator in ORDER or _is_number(left) and _is_number(right):
            try:
                l, r = float(left), float(right)
            except ValueError:
                raise VMError(f"No se pueden comparar '{left}' y '{right}' con {operator}.")
            if operator in ORDER:
                return ORDER[operator](l, r)
            return (l == r) if operator == "==" else (l != r)
        return (left == right) if operator == "==" else (left != right)

    def _device(self, ident):
        dev = self.store.get_device(ident)
        if dev is None:
            raise VMError(f"Dispositivo '{ident}' no encontrado en tiempo de ejecución.")
        return dev

    def _set_state(self, ins):
        ident, value = ins.args                         # 1. identificar la operación
        dev = self._device(ident)                       # 2. obtener el dispositivo
        info = TYPE_CATALOG[dev["tipo"]]
        new = info.on if value == "ON" else info.off if value == "OFF" else None
        if new is None or new not in info.states:       # 3. validar el estado solicitado
            raise VMError(f"Estado '{value}' inválido para {dev['tipo']}.")
        self.store.set_state(ident, new)                # 4. actualizar el estado
        self._out(ins.line, True, f"{ident} {info.phrases.get(new, new.lower())} correctamente.")   # 5-6. guardar y notificar

    def _set_value(self, ins):
        ident, value = ins.args
        dev = self._device(ident)
        info = TYPE_CATALOG[dev["tipo"]]
        if not info.numeric or not info.lo <= float(value) <= info.hi:
            raise VMError(f"Valor '{value}' inválido para {dev['tipo']}.")
        self.store.set_state(ident, fmt_number(value))
        self._out(ins.line, True, f"Lectura de {ident} fijada en {fmt_number(value)} {info.unit}.")

    def _send_email(self, ins):
        to, body = ins.args
        try:
            self.mailer.send(to, body)
        except Exception as e:                          # servicio externo: no rompe la VM
            self._out(ins.line, False, f"No se pudo enviar el correo a {to}: {e}")
            return
        self._out(ins.line, True, f"Correo enviado a {to}.")
