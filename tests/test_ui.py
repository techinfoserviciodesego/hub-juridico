from hub.ui import comun
from hub.ui.comun import sin_markdown


def test_espera_entre_recargas(monkeypatch):
    monkeypatch.setitem(comun._ultima_forzada, "t", 0.0)
    assert comun.espera_recarga(1000) == 0
    assert comun.espera_recarga(1001) == 5
    assert comun.espera_recarga(1299) == 1
    assert comun.espera_recarga(1300) == 0


def test_sin_markdown():
    assert sin_markdown("[a](http://x) ![i](y) <b>") == r"\[a\]\(http\://x\) \!\[i\]\(y\) \<b\>"
    assert sin_markdown(None) == "None"
