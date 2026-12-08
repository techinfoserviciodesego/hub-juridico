"""Datos de ejemplo (inventados) con la misma forma que las páginas de Notion.

Se usan cuando no hay token: así la app se puede abrir y probar sin conexión.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

NOMBRES = [
    "Clínica Veterinaria San Pedro", "Hospital Veterinario del Valle", "Laboratorio Clínico Sonora",
    "Centro Médico Pitic", "Veterinaria Los Arcos", "Análisis Clínicos Navojoa", "Hospital Ángeles del Norte",
    "Laboratorio Médico Kino", "Clínica Animal Cajeme", "Diagnóstico Integral Guaymas", "Veterinaria Mascotas Felices",
    "Laboratorio Bioquímico del Pacífico", "Clínica Dental Sonrisa", "Hospital Veterinario Monterrey",
    "Laboratorio Clínico Guadalajara", "Veterinaria Pet Center Mérida",
]
SUCURSALES = ["Hermosillo"] * 10 + ["Monterrey", "Guadalajara", "Mérida", "Corporativo", "Occidente", "Mexico"]
ESTATUS = ["COBRANZA EXTRAJUDICIAL", "CONVENIO FORMAL", "CONVENIO INFORMAL", "PROSPECTO A DEMANDA",
           "DEMANDA", "PAGADO/RESUELTO", "INCOBRABLE"]
ESTADOS = ["Cliente", "Promesa de pago", "Convenio / reestructura", "Recado con tercero", "Promesa incumplida"]


def _t(tipo: str, valor):
    if tipo in ("title", "rich_text"):
        return {"type": tipo, tipo: [{"plain_text": valor}] if valor else []}
    if tipo in ("select", "status"):
        return {"type": tipo, tipo: {"name": valor} if valor else None}
    if tipo == "number":
        return {"type": "number", "number": valor}
    if tipo == "date":
        return {"type": "date", "date": {"start": valor} if valor else None}
    raise ValueError(tipo)


def generar(semilla: int = 7) -> dict[str, list[dict]]:
    rnd = random.Random(semilla)
    hoy = date.today()
    vigente, juridico = [], []
    for i, (nombre, suc) in enumerate(zip(NOMBRES, SUCURSALES)):
        if i % 3 != 2:  # dos de cada tres con cobranza vigente
            dias = rnd.randint(10, 200)
            prioridad = "Baja" if dias <= 60 else "Media" if dias <= 120 else "Alta"
            saldo = round(rnd.uniform(4_000, 90_000), 2)
            vigente.append({
                "id": f"demo-v{i}", "url": f"https://www.notion.so/demo-v{i}",
                "properties": {
                    "Título": _t("title", f"V-{1000 + i}"),
                    "Cliente": _t("rich_text", nombre),
                    "Saldo Total": _t("number", saldo),
                    "Prioridad": _t("select", prioridad),
                    "Estado": _t("status", rnd.choice(ESTADOS)),
                    "Estatus morosidad": _t("select", "Vigente" if i != 4 else "Expirados"),
                    "Vencimiento": _t("date", (hoy - timedelta(days=dias)).isoformat()),
                },
            })
        if i % 2 == 0:  # la mitad con cobranza jurídica (algunos con varios documentos)
            for j in range(rnd.randint(1, 3)):
                juridico.append({
                    "id": f"demo-j{i}-{j}", "url": f"https://www.notion.so/demo-j{i}-{j}",
                    "properties": {
                        "Clave": _t("title", f"J-{2000 + i}-{j}"),
                        "Cliente": _t("rich_text", nombre.upper() if j else nombre),
                        " Saldo Total ": _t("number", round(rnd.uniform(15_000, 250_000), 2)),
                        "Estatus": _t("select", ESTATUS[i % len(ESTATUS)]),
                        "Fecha de Vencimiento": _t("date", (hoy - timedelta(days=rnd.randint(200, 700))).isoformat()),
                        "Zona": _t("select", suc),
                    },
                })
    return {"vigente": vigente, "juridico": juridico}
