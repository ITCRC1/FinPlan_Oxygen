# -*- coding: utf-8 -*-
"""EL TIPO DE CAMBIO VIAJA UNA SOLA VEZ AL CLONAR UN ESCENARIO.

`_clone_scenario_data` copiaba el TC dos veces: una en un bucle propio y otra
dentro de `COPY_DATASETS["rates"]`. Toda foto mensual y todo rollover de
Budget→Forecast nacían con **24 filas de tipo de cambio en vez de 12**, dos por
mes.

Medido en producción el 2026-12-29, al sacar la foto de agosto de Oxygen: el
P&L del clon cuadraba al centavo con el original y OPEX, costos y planilla
tenían las mismas filas — sólo el TC venía duplicado. Por eso nadie lo vio en
meses: no mueve un número. `get_tc` lee la primera fila y las dos valen lo
mismo.

**Lo que rompía es a futuro.** Corregir el TC de un mes edita UNA de las dos
filas y deja la otra vieja esperando. El día que el sistema lea esa, los
salarios en colones salen mal y nada avisa — es el mismo modo de falla que el
proyecto ya conoce: el total sigue cuadrando y la plata cambia sola.

Y rompía la regla escrita en CLAUDE.md §11.7: todo escenario BUDGET o FORECAST
tiene exactamente 12 filas de TC.
"""
from __future__ import annotations

import inspect


def _fuente() -> str:
    from app.api.scenarios_api import _clone_scenario_data

    return inspect.getsource(_clone_scenario_data)


def test_el_clon_no_copia_el_tc_por_su_cuenta():
    """El TC se copia por la lista de datasets, no por un bucle aparte.

    Si vuelve el bucle, vuelven las 24 filas — y vuelven sin dar error.
    """
    fuente = _fuente()
    assert "db.add(ExchangeRate(" not in fuente, (
        "el clon volvió a copiar el TC por su cuenta: con `COPY_DATASETS[\"rates\"]` "
        "eso lo duplica")
    assert "select(ExchangeRate)" not in fuente, (
        "el clon volvió a leer el TC aparte")


def test_el_tc_sigue_estando_declarado_en_los_datasets():
    """Quitar el bucle sólo es correcto porque la lista ya lo trae.

    Si alguien vacía `rates` «porque ya se copia en el clon», el escenario nuevo
    se queda SIN tipo de cambio y todo salario en colones se va a cero.
    """
    from app.api.scenarios_api import COPY_DATASETS
    from app.models.exchange_rate import ExchangeRate

    todos = [M for models in COPY_DATASETS.values() for M in models]
    assert ExchangeRate in todos, "el TC dejó de viajar al clonar"
    assert todos.count(ExchangeRate) == 1, "el TC está declarado dos veces"


def test_cada_modelo_viaja_una_sola_vez():
    """Ningún dataset puede estar declarado dos veces: sería el mismo defecto
    con otra tabla, y tampoco daría error."""
    from app.api.scenarios_api import COPY_DATASETS

    todos = [M for models in COPY_DATASETS.values() for M in models]
    repetidos = {M.__name__ for M in todos if todos.count(M) > 1}
    assert not repetidos, f"declarados dos veces: {sorted(repetidos)}"
