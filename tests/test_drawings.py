# SPDX-License-Identifier: GPL-3.0-or-later
"""The parameter sheet's layout: numbers only. ``python drawings.py`` draws
that sheet last, after minutes of analysis, so check here that it will fit."""
import dataclasses

import pytest

from drawings import PARAM_SHEET_ROW_H, PARAM_SHEET_ROW_MIN, parameter_rows
from saburo import Params, parameter_docs

DOCS = parameter_docs(Params())


def test_every_parameter_fits_on_the_sheet():
    """Each parameter has one row, two columns hold them all, and the rows
    stay readable."""
    rows, per_col, row_h = parameter_rows(DOCS)
    assert [d for _, d in rows if d is not None] == DOCS
    assert len(rows) <= 2 * per_col
    assert PARAM_SHEET_ROW_MIN <= row_h <= PARAM_SHEET_ROW_H


def test_a_section_title_stays_with_its_parameters():
    """A title that would end the first column takes its first parameter along."""
    first, second = (dataclasses.replace(DOCS[0], section=s) for s in ("first", "second"))
    rows, per_col, _ = parameter_rows([first, second, second, second])
    assert rows[per_col - 1][1] is not None
    rows, per_col, _ = parameter_rows([first, second, second])      # title "second" is row 3 of 5
    assert rows[2] == ("second", None) and per_col == 4


def test_too_many_parameters_are_refused():
    """A list that would run into the title block is an error, not a mess."""
    with pytest.raises(ValueError, match="split it over two sheets"):
        parameter_rows(DOCS + DOCS)
