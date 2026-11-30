"""Catálogo de tipos de dispositivo y dispositivos iniciales.

Es la única fuente de verdad para: operaciones permitidas por tipo,
estados válidos y la traducción ON/OFF (IR) -> estado concreto.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class TypeInfo:
    ops: tuple        # operaciones permitidas
    states: tuple     # estados válidos
    on: str           # estado al que mapea SET_STATE x ON
    off: str          # estado al que mapea SET_STATE x OFF


TYPE_CATALOG = {
    "LED": TypeInfo(("ENCENDER", "APAGAR", "CONSULTAR"),
                    ("ENCENDIDO", "APAGADO"), "ENCENDIDO", "APAGADO"),
    "VENTILADOR": TypeInfo(("ENCENDER", "APAGAR", "CONSULTAR"),
                           ("ENCENDIDO", "APAGADO"), "ENCENDIDO", "APAGADO"),
    "ALARMA": TypeInfo(("ACTIVAR", "DESACTIVAR", "CONSULTAR"),
                       ("ACTIVADA", "DESACTIVADA"), "ACTIVADA", "DESACTIVADA"),
}

# Operación del lenguaje -> valor abstracto del IR
OP_TO_VALUE = {"ENCENDER": "ON", "APAGAR": "OFF", "ACTIVAR": "ON", "DESACTIVAR": "OFF"}

DEFAULT_DEVICES = [
    ("led1", "LED", "APAGADO"),
    ("led2", "LED", "ENCENDIDO"),
    ("alarma1", "ALARMA", "ACTIVADA"),
    ("ventilador1", "VENTILADOR", "APAGADO"),
]

ALL_STATES = ("ENCENDIDO", "APAGADO", "ACTIVADA", "DESACTIVADA")
