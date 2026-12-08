"""Semáforo de servicio: qué ve la sucursal según en qué apartado y etapa está el cliente.

PRELIMINAR: las reglas salen de la reunión con Luis (CI) y están pendientes de confirmar con
Jurídico y Cobranza. Cambiarlas aquí es lo único que hace falta; la interfaz no tiene reglas propias.
"""

from __future__ import annotations

VERDE, AMARILLO, ROJO = "verde", "amarillo", "rojo"
NIVEL = {VERDE: 0, AMARILLO: 1, ROJO: 2}
COLOR = {VERDE: "green", AMARILLO: "orange", ROJO: "red"}
ICONO = {VERDE: ":material/check_circle:", AMARILLO: ":material/warning:", ROJO: ":material/block:"}
TITULO = {VERDE: "Puede darse servicio", AMARILLO: "Servicio con condiciones", ROJO: "Requiere autorización"}

SIN_ADEUDO = (VERDE, "No aparece en cobranza vigente ni en cobranza jurídica.")

# Cobranza jurídica (Clientes Mayores > 6 Meses), por su campo «Estatus».
JURIDICO = {
    "PAGADO/RESUELTO": (VERDE, "El adeudo ya está resuelto."),
    "CONVENIO FORMAL": (AMARILLO, "Tiene convenio. Confirma con Jurídico que va al corriente antes de dar servicio."),
    "CONVENIO JUDICIAL": (AMARILLO, "Tiene convenio. Confirma con Jurídico que va al corriente antes de dar servicio."),
    "CONVENIO INFORMAL": (AMARILLO, "Tiene convenio. Confirma con Jurídico que va al corriente antes de dar servicio."),
    "COBRANZA EXTRAJUDICIAL": (ROJO, "Está en cobranza jurídica. No des servicio sin autorización de Jurídico."),
    "PROSPECTO A DEMANDA": (ROJO, "Está en cobranza jurídica. No des servicio sin autorización de Jurídico."),
    "DEMANDA": (ROJO, "Está en demanda. No des servicio sin autorización de Jurídico."),
    "PROSPECTO A INCOBRABLE": (ROJO, "No des servicio sin autorización de Jurídico."),
    "INCOBRABLE": (ROJO, "No des servicio sin autorización de Jurídico."),
}
JURIDICO_OTRO = (AMARILLO, "Consulta con Jurídico antes de dar servicio.")

# Cobranza vigente (Estatus Clientes Cobranza), por su «Prioridad» (se calcula por días de mora).
VIGENTE = {
    "Baja": (AMARILLO, "Adeudo de hasta 2 meses. Puedes dar servicio; recuérdale al cliente su saldo."),
    "Media": (AMARILLO, "Adeudo de 2 a 4 meses. Consulta con Cobranza antes de dar servicio."),
    "Alta": (ROJO, "Adeudo de más de 4 meses. No des servicio sin autorización de Cobranza."),
}
VIGENTE_OTRO = (AMARILLO, "Consulta con Cobranza antes de dar servicio.")
VIGENTE_RESUELTO = {"Pagado/Resuelto"}


def regla(apartado: str, etapa: str | None, estado: str | None = None) -> tuple[str, str]:
    """(color, mensaje) de un registro."""
    if apartado == "juridico":
        return JURIDICO.get((etapa or "").strip().upper(), JURIDICO_OTRO)
    if estado in VIGENTE_RESUELTO:
        return (VERDE, "El adeudo ya está resuelto.")
    return VIGENTE.get((etapa or "").strip(), VIGENTE_OTRO)


def peor(reglas: list[tuple[str, str]]) -> tuple[str, str]:
    """La regla más restrictiva; sin reglas, sin adeudo. Con empate gana la última (jurídico va al final)."""
    resultado = SIN_ADEUDO
    for r in reglas:
        if NIVEL[r[0]] >= NIVEL[resultado[0]]:
            resultado = r
    return resultado
