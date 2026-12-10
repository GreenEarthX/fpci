"""The Forward Plant Cost Index (FPCI).

A forward cost-escalation curve for chemical-process and energy plant capital,
defined on the CEPCI scale. The published history is CEPCI and is cited as such;
the forward values are FPCI and are ours.

    >>> from fpci import read_history, fit, curve
    >>> obs = read_history()
    >>> model = fit([o.year for o in obs], [o.level for o in obs])
    >>> curve(model)[-1].year
    2040
"""

from . import constants, data, model
from .data import DataError, Observation, log_growth, provenance, read_history
from .model import Fit, ForecastRow, ModelError, curve, effective_weights, fit

__all__ = [
    "constants",
    "data",
    "model",
    "DataError",
    "ModelError",
    "Observation",
    "Fit",
    "ForecastRow",
    "read_history",
    "fit",
    "curve",
    "effective_weights",
    "log_growth",
    "provenance",
    "version",
]

version = constants.VERSION
