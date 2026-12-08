import pandas as pd

from hub.datos import carga, demo, reglas, transformacion as tf


def _datos():
    p = demo.generar()
    reg = tf.registros_df(p["vigente"], p["juridico"])
    return reg, tf.clientes_df(reg)


def test_normalizar():
    assert tf.normalizar("  Clínica Veterinaria S.A. ") == "clinica veterinaria s a"
    assert tf.normalizar(None) == ""


def test_solo_vigente_se_muestra():
    p = demo.generar()
    reg = tf.registros_df(p["vigente"], p["juridico"])
    # demo: el registro 4 viene como "Expirados" y no debe aparecer
    assert "V-1004" not in set(reg["clave"])
    assert set(reg["apartado"]) == {"vigente", "juridico"}


def test_campos_con_espacios_se_leen():
    reg, _ = _datos()
    assert (reg.loc[reg["apartado"] == "juridico", "saldo"] > 0).all()


def test_une_por_nombre_sin_importar_mayusculas():
    _, cli = _datos()
    # demo: los documentos jurídicos extra vienen en MAYÚSCULAS; se unen al mismo cliente
    assert cli["llave"].is_unique
    sp = cli[cli["llave"] == tf.normalizar("Clínica Veterinaria San Pedro")].iloc[0]
    assert sp["apartados"] == ["vigente", "juridico"]


def test_semaforo_peor_caso():
    assert reglas.peor([]) == reglas.SIN_ADEUDO
    amarillo = reglas.regla("vigente", "Baja")
    rojo = reglas.regla("juridico", "DEMANDA")
    assert reglas.peor([amarillo, rojo])[0] == reglas.ROJO
    assert reglas.regla("juridico", "convenio formal")[0] == reglas.AMARILLO
    assert reglas.regla("juridico", "algo nuevo") == reglas.JURIDICO_OTRO
    assert reglas.regla("vigente", "Alta", "Pagado/Resuelto")[0] == reglas.VERDE


def test_buscar():
    _, cli = _datos()
    r = tf.buscar(cli, "san pedro")
    assert list(r["cliente"]) == ["Clínica Veterinaria San Pedro"]
    assert tf.buscar(cli, "J-2000").iloc[0]["cliente"] == "Clínica Veterinaria San Pedro"
    assert tf.buscar(cli, "no existe").empty
    assert tf.buscar(cli, "").empty


def test_de_sucursal():
    _, cli = _datos()
    her = tf.de_sucursal(cli, "hermosillo")
    assert len(her) > 0 and her["sucursales"].map(lambda s: "Hermosillo" in s).all()
    assert len(tf.de_sucursal(cli, "")) == len(cli)


def test_sin_token_usa_demo():
    d = carga.cargar(None)
    assert d.origen == "demo" and not d.clientes.empty


def test_copia_en_disco_ida_y_vuelta(tmp_path, monkeypatch):
    monkeypatch.setattr(carga, "CACHE_DIR", tmp_path)
    reg, cli = _datos()
    d = carga.Datos(reg, cli, "notion", pd.Timestamp.now().to_pydatetime(), "produccion")
    carga._guardar(d)
    leida = carga._leer_cache(carga._ruta_cache("produccion"))
    pd.testing.assert_frame_equal(leida.registros.reset_index(drop=True), reg.reset_index(drop=True), check_dtype=False)
    assert len(leida.clientes) == len(cli)
