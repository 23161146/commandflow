"""Catálogo de tipos de dispositivo del hogar inteligente y dispositivos iniciales.

Es la única fuente de verdad para: operaciones permitidas por tipo,
estados válidos, la traducción ON/OFF (IR) -> estado concreto y los
sensores numéricos (rango y unidad).
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class TypeInfo:
    ops: tuple                         # operaciones permitidas
    states: tuple = ()                 # estados válidos (vacío en sensores numéricos)
    on: Optional[str] = None           # estado al que mapea SET_STATE x ON
    off: Optional[str] = None          # estado al que mapea SET_STATE x OFF
    phrases: dict = field(default_factory=dict)   # estado -> texto para el mensaje de resultado
    numeric: bool = False              # True = sensor con valor numérico (se compara con >, <, ...)
    lo: float = 0                      # rango válido del valor numérico
    hi: float = 0
    unit: str = ""                     # unidad para mostrar (p. ej. "°C")


TYPE_CATALOG = {
    "LUZ": TypeInfo(("ENCENDER", "APAGAR", "CONSULTAR"),
                    ("ENCENDIDO", "APAGADO"), "ENCENDIDO", "APAGADO",
                    {"ENCENDIDO": "encendida", "APAGADO": "apagada"}),
    "VENTILADOR": TypeInfo(("ENCENDER", "APAGAR", "CONSULTAR"),
                           ("ENCENDIDO", "APAGADO"), "ENCENDIDO", "APAGADO",
                           {"ENCENDIDO": "encendido", "APAGADO": "apagado"}),
    "PUERTA": TypeInfo(("ABRIR", "CERRAR", "CONSULTAR"),
                       ("ABIERTA", "CERRADA"), "ABIERTA", "CERRADA",
                       {"ABIERTA": "abierta", "CERRADA": "cerrada"}),
    "ALARMA": TypeInfo(("ACTIVAR", "DESACTIVAR", "CONSULTAR"),
                       ("ACTIVADA", "DESACTIVADA"), "ACTIVADA", "DESACTIVADA",
                       {"ACTIVADA": "activada", "DESACTIVADA": "desactivada"}),
    # Sensor simulado: no se enciende ni se abre; su valor se fija con AJUSTAR (simula una lectura).
    "SENSOR_TEMPERATURA": TypeInfo(("AJUSTAR", "CONSULTAR"), numeric=True, lo=-20, hi=60, unit="°C"),
}

# Operación del lenguaje -> valor abstracto del IR (solo dispositivos de dos estados)
OP_TO_VALUE = {"ENCENDER": "ON", "APAGAR": "OFF",
               "ABRIR": "ON", "CERRAR": "OFF",
               "ACTIVAR": "ON", "DESACTIVAR": "OFF"}

# Operadores de comparación: igualdad para cualquier tipo, orden solo para sensores numéricos
EQUALITY_OPS = ("==", "!=")
ORDER_OPS = (">", "<", ">=", "<=")

DEFAULT_DEVICES = [
    ("luz_sala", "LUZ", "APAGADO"),
    ("luz_cocina", "LUZ", "ENCENDIDO"),
    ("ventilador1", "VENTILADOR", "APAGADO"),
    ("puerta_principal", "PUERTA", "CERRADA"),
    ("alarma1", "ALARMA", "ACTIVADA"),
    ("temperatura", "SENSOR_TEMPERATURA", "24"),
]

ALL_STATES = ("ENCENDIDO", "APAGADO", "ABIERTA", "CERRADA", "ACTIVADA", "DESACTIVADA")


def fmt_number(x):
    """24.0 -> '24'; 24.5 -> '24.5' (los valores del sensor se guardan como texto)."""
    x = float(x)
    return str(int(x)) if x == int(x) else str(x)
