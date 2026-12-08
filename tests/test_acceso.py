import json
import time

import pytest

from hub.ui import acceso, comun
from hub.ui.acceso import correo_valido
from hub.ui.comun import sin_markdown


def test_auditar_deja_un_renglon_json(monkeypatch, capsys):
    monkeypatch.setattr(acceso, "auth_configurado", lambda: True)
    monkeypatch.setattr(acceso, "correo_usuario", lambda: "ana@desego.com")
    acceso.auditar("consulta", "abc")
    renglon = json.loads(capsys.readouterr().out)
    assert (renglon["accion"], renglon["usuario"], renglon["cliente"]) == ("consulta", "ana@desego.com", "abc")


def test_espera_entre_recargas(monkeypatch):
    monkeypatch.setitem(comun._ultima_forzada, "t", 0.0)
    assert comun.espera_recarga(1000) == 0
    assert comun.espera_recarga(1001) == 5
    assert comun.espera_recarga(1299) == 1
    assert comun.espera_recarga(1300) == 0


def test_inquilino():
    tid = "11111111-2222-3333-4444-555555555555"
    url = f"https://login.microsoftonline.com/{tid}/v2.0/.well-known/openid-configuration"
    assert acceso.inquilino_valido(tid.upper(), url)
    assert not acceso.inquilino_valido("99999999-2222-3333-4444-555555555555", url)
    assert not acceso.inquilino_valido(None, url)
    assert acceso.inquilino_valido(None, "https://login.microsoftonline.com/desego.com/v2.0/x")


def test_sesion_vencida():
    assert not acceso.sesion_vencida(time.time() - 3600)
    assert acceso.sesion_vencida(time.time() - (acceso.HORAS_SESION + 1) * 3600)
    assert acceso.sesion_vencida(None)


def test_sin_markdown():
    assert sin_markdown("[a](http://x) ![i](y) <b>") == r"\[a\]\(http\://x\) \!\[i\]\(y\) \<b\>"
    assert sin_markdown(None) == "None"


@pytest.mark.parametrize("correo", ["ana@desego.com", "ANA@DESEGO.COM", " ana@desego.com "])
def test_correos_desego(correo):
    assert correo_valido(correo)


@pytest.mark.parametrize("correo", ["ana@gmail.com", "ana@desego.com.mx", "ana@otrodesego.com",
                                    "ana@desego.com.evil.mx", "", None])
def test_correos_fuera(correo):
    assert not correo_valido(correo)


def test_en_la_nube_sin_inicio_de_sesion_no_abre(monkeypatch):
    class Detenida(Exception):
        pass

    def detener():
        raise Detenida

    monkeypatch.setattr(acceso, "auth_configurado", lambda: False)
    monkeypatch.setattr(acceso.st, "error", lambda *a, **k: None)
    monkeypatch.setattr(acceso.st, "stop", detener)
    monkeypatch.delenv("K_SERVICE", raising=False)
    acceso.puerta()  # en local abre sin login (demo)
    monkeypatch.setenv("K_SERVICE", "hub-servicios")
    with pytest.raises(Detenida):
        acceso.puerta()
