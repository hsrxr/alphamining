from __future__ import annotations

from typing import Callable, Iterable

import numpy as np
import pandas as pd
from gplearn.functions import make_function


def _to_float_array(x: np.ndarray) -> np.ndarray:
    return np.asarray(x, dtype=float)


def _finite(x: np.ndarray) -> np.ndarray:
    return np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)


def _protected_log(x: np.ndarray) -> np.ndarray:
    values = _to_float_array(x)
    return np.log(np.abs(values) + 1e-12)


def _protected_abs(x: np.ndarray) -> np.ndarray:
    return np.abs(_to_float_array(x))


def _protected_sqrt(x: np.ndarray) -> np.ndarray:
    return np.sqrt(np.abs(_to_float_array(x)))


def _protected_neg(x: np.ndarray) -> np.ndarray:
    return -_to_float_array(x)


def _protected_sign(x: np.ndarray) -> np.ndarray:
    return np.sign(_to_float_array(x))


def _protected_rank(x: np.ndarray) -> np.ndarray:
    values = _to_float_array(x)
    mask = np.isfinite(values)
    if not np.any(mask):
        return np.zeros_like(values, dtype=float)

    result = np.full(values.shape, np.nan, dtype=float)
    ranked = pd.Series(values[mask]).rank(method="average", pct=True).to_numpy()
    result[mask] = ranked
    return _finite(result)


def _protected_add(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return _finite(_to_float_array(x) + _to_float_array(y))


def _protected_subtract(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return _finite(_to_float_array(x) - _to_float_array(y))


def _protected_multiply(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return _finite(_to_float_array(x) * _to_float_array(y))


def _protected_divide(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    numerator = _to_float_array(x)
    denominator = _to_float_array(y)
    result = np.zeros_like(numerator, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        np.divide(
            numerator,
            denominator,
            out=result,
            where=np.abs(denominator) > 1e-12,
        )
    return _finite(result)


def _protected_min(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return _finite(np.minimum(_to_float_array(x), _to_float_array(y)))


def _protected_max(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return _finite(np.maximum(_to_float_array(x), _to_float_array(y)))


def _protected_power(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    base = np.clip(np.abs(_to_float_array(x)), 0.0, 1e6)
    exponent = np.clip(_to_float_array(y), -5.0, 5.0)
    safe_base = np.where((base <= 1e-12) & (exponent < 0), 1e-12, base)
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        result = np.power(safe_base, exponent)
    result = np.where((base <= 1e-12) & (exponent < 0), 0.0, result)
    return _finite(result)


def _rolling_series(x: np.ndarray, window: int, reducer: str) -> np.ndarray:
    values = _to_float_array(x)
    series = pd.Series(values)
    if reducer == "mean":
        output = series.rolling(window=window, min_periods=1).mean()
    elif reducer == "std":
        output = series.rolling(window=window, min_periods=1).std(ddof=0)
    elif reducer == "min":
        output = series.rolling(window=window, min_periods=1).min()
    elif reducer == "max":
        output = series.rolling(window=window, min_periods=1).max()
    else:
        raise ValueError(f"Unsupported reducer: {reducer}")
    return _finite(output.to_numpy())


def build_ts_delay(window: int) -> Callable[[np.ndarray], np.ndarray]:
    def _delay(x: np.ndarray) -> np.ndarray:
        values = _to_float_array(x)
        result = np.full_like(values, np.nan, dtype=float)
        if window < len(values):
            result[window:] = values[:-window]
        return _finite(result)

    return _delay


def build_ts_delta(window: int) -> Callable[[np.ndarray], np.ndarray]:
    def _delta(x: np.ndarray) -> np.ndarray:
        values = _to_float_array(x)
        delayed = build_ts_delay(window)(values)
        return _finite(values - delayed)

    return _delta


def build_ts_mean(window: int) -> Callable[[np.ndarray], np.ndarray]:
    def _mean(x: np.ndarray) -> np.ndarray:
        return _rolling_series(x, window=window, reducer="mean")

    return _mean


def build_ts_std(window: int) -> Callable[[np.ndarray], np.ndarray]:
    def _std(x: np.ndarray) -> np.ndarray:
        return _rolling_series(x, window=window, reducer="std")

    return _std


def build_ts_min(window: int) -> Callable[[np.ndarray], np.ndarray]:
    def _min(x: np.ndarray) -> np.ndarray:
        return _rolling_series(x, window=window, reducer="min")

    return _min


def build_ts_max(window: int) -> Callable[[np.ndarray], np.ndarray]:
    def _max(x: np.ndarray) -> np.ndarray:
        return _rolling_series(x, window=window, reducer="max")

    return _max


def build_factor_function_set() -> list:
    return [
        make_function(function=_protected_abs, name="abs", arity=1),
        make_function(function=_protected_log, name="log", arity=1),
        make_function(function=_protected_neg, name="neg", arity=1),
        make_function(function=_protected_rank, name="rank", arity=1),
        make_function(function=_protected_sign, name="sign", arity=1),
        make_function(function=_protected_sqrt, name="sqrt", arity=1),
        make_function(function=_protected_add, name="add", arity=2),
        make_function(function=_protected_subtract, name="sub", arity=2),
        make_function(function=_protected_multiply, name="mul", arity=2),
        make_function(function=_protected_divide, name="div", arity=2),
        make_function(function=_protected_min, name="min", arity=2),
        make_function(function=_protected_max, name="max", arity=2),
        make_function(function=_protected_power, name="pow", arity=2),
        make_function(function=build_ts_delay(1), name="ts_delay_1", arity=1),
        make_function(function=build_ts_delta(1), name="ts_delta_1", arity=1),
        make_function(function=build_ts_mean(5), name="ts_mean_5", arity=1),
        make_function(function=build_ts_std(5), name="ts_std_5", arity=1),
        make_function(function=build_ts_min(5), name="ts_min_5", arity=1),
        make_function(function=build_ts_max(5), name="ts_max_5", arity=1),
    ]


def get_factor_function_names(functions: Iterable) -> list[str]:
    return [getattr(function, "name", str(function)) for function in functions]


make_ts_delay = build_ts_delay
make_ts_delta = build_ts_delta
make_ts_mean = build_ts_mean
make_ts_std = build_ts_std
make_ts_min = build_ts_min
make_ts_max = build_ts_max
make_custom_function_set = build_factor_function_set
function_set_names = get_factor_function_names