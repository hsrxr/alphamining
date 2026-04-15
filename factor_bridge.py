from __future__ import annotations

from dataclasses import dataclass
import numbers
import warnings
from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd
import qlib
from gplearn._program import _Program
from gplearn.fitness import make_fitness
from qlib.constant import REG_US
from qlib.data import D
from scipy.stats import ConstantInputWarning


DEFAULT_FIELDS = ["$open", "$close", "$high", "$low", "$volume"]


@dataclass(slots=True)
class FactorEvaluation:
    expression: str
    factor: pd.Series
    daily_ic: pd.Series
    rank_ic: float
    icir: float


def load_qlib_feature_frame(
    provider_uri: str,
    fields: Sequence[str] = DEFAULT_FIELDS,
    market: str = "all",
    start_time: str = "2020-01-01",
    end_time: str = "2020-01-31",
) -> pd.DataFrame:
    qlib.init(provider_uri=str(provider_uri), region=REG_US)
    frame = D.features(
        instruments={"market": market, "filter_pipe": []},
        fields=list(fields),
        start_time=start_time,
        end_time=end_time,
        freq="day",
    )
    if not isinstance(frame.index, pd.MultiIndex):
        raise ValueError("Expected a MultiIndex frame from qlib.data.D.features.")
    return frame.sort_index()


def build_forward_return(
    frame: pd.DataFrame,
    price_field: str = "$close",
    horizon: int = 1,
) -> pd.Series:
    close = frame[price_field].astype(float)
    instrument_level = close.index.names[-1]
    forward_close = close.groupby(level=instrument_level, group_keys=False).shift(-horizon)
    return (forward_close / close) - 1.0


def subset_instruments(frame: pd.DataFrame, max_instruments: int | None) -> pd.DataFrame:
    if max_instruments is None:
        return frame
    instrument_level = frame.index.names[-1]
    selected = frame.index.get_level_values(instrument_level).unique()[:max_instruments]
    return frame.loc[frame.index.get_level_values(instrument_level).isin(selected)]


def build_training_frame(
    provider_uri: str,
    fields: Sequence[str] = DEFAULT_FIELDS,
    market: str = "all",
    start_time: str = "2020-01-01",
    end_time: str = "2020-01-31",
    max_instruments: int | None = 20,
) -> tuple[pd.DataFrame, pd.Series]:
    frame = load_qlib_feature_frame(
        provider_uri=provider_uri,
        fields=fields,
        market=market,
        start_time=start_time,
        end_time=end_time,
    )
    frame = subset_instruments(frame, max_instruments=max_instruments)
    target = build_forward_return(frame)
    valid_rows = frame.notna().all(axis=1) & target.notna()
    return frame.loc[valid_rows], target.loc[valid_rows]


def frame_to_xy(frame: pd.DataFrame, target: pd.Series) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    aligned_target = target.loc[frame.index]
    dates = frame.index.get_level_values(0).to_numpy()
    return (
        frame.to_numpy(dtype=float),
        aligned_target.to_numpy(dtype=float),
        dates,
    )


def _format_constant(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{float(value):.12g}"


def _apply_rank(series: pd.Series) -> pd.Series:
    return series.groupby(level=0, group_keys=False, sort=False).rank(method="average", pct=True)


def _apply_time_series(series: pd.Series, window: int, reducer: str) -> pd.Series:
    instrument_level = series.index.names[-1]

    def _reduce(group: pd.Series) -> pd.Series:
        if reducer == "delay":
            return group.shift(window)
        if reducer == "delta":
            return group - group.shift(window)
        rolled = group.rolling(window=window, min_periods=1)
        if reducer == "mean":
            return rolled.mean()
        if reducer == "std":
            return rolled.std(ddof=0)
        if reducer == "min":
            return rolled.min()
        if reducer == "max":
            return rolled.max()
        raise ValueError(f"Unsupported time-series reducer: {reducer}")

    return series.groupby(level=instrument_level, group_keys=False, sort=False).apply(_reduce)


def _consume_expression(nodes: list, index: int, feature_names: Sequence[str]) -> tuple[str, int]:
    node = nodes[index]
    if isinstance(node, numbers.Integral):
        return feature_names[int(node)], index + 1
    if isinstance(node, numbers.Real):
        return _format_constant(float(node)), index + 1

    arity = getattr(node, "arity", None)
    name = getattr(node, "name", str(node))
    if arity is None:
        raise TypeError(f"Unsupported program node: {node!r}")

    expressions: list[str] = []
    next_index = index + 1
    for _ in range(arity):
        expression, next_index = _consume_expression(nodes, next_index, feature_names)
        expressions.append(expression)
    return f"{name}({', '.join(expressions)})", next_index


def _consume_series(nodes: list, index: int, frame: pd.DataFrame, feature_names: Sequence[str]) -> tuple[str, pd.Series, int]:
    node = nodes[index]
    if isinstance(node, numbers.Integral):
        feature_name = feature_names[int(node)]
        return feature_name, frame[feature_name].astype(float), index + 1
    if isinstance(node, numbers.Real):
        constant = float(node)
        return _format_constant(constant), pd.Series(constant, index=frame.index, dtype=float), index + 1

    arity = getattr(node, "arity", None)
    name = getattr(node, "name", str(node))
    if arity is None:
        raise TypeError(f"Unsupported program node: {node!r}")

    expressions: list[str] = []
    values: list[pd.Series] = []
    next_index = index + 1
    for _ in range(arity):
        expression, value, next_index = _consume_series(nodes, next_index, frame, feature_names)
        expressions.append(expression)
        values.append(value)

    if arity == 1:
        child = values[0]
        if name == "abs":
            result = child.abs()
        elif name == "log":
            result = np.log(child.abs() + 1e-12)
        elif name == "neg":
            result = -child
        elif name == "rank":
            result = _apply_rank(child)
        elif name == "sign":
            result = np.sign(child)
        elif name == "sqrt":
            result = np.sqrt(child.abs())
        elif name == "ts_delay_1":
            result = _apply_time_series(child, window=1, reducer="delay")
        elif name == "ts_delta_1":
            result = _apply_time_series(child, window=1, reducer="delta")
        elif name == "ts_mean_5":
            result = _apply_time_series(child, window=5, reducer="mean")
        elif name == "ts_std_5":
            result = _apply_time_series(child, window=5, reducer="std")
        elif name == "ts_min_5":
            result = _apply_time_series(child, window=5, reducer="min")
        elif name == "ts_max_5":
            result = _apply_time_series(child, window=5, reducer="max")
        else:
            raise ValueError(f"Unsupported unary function: {name}")
    elif arity == 2:
        left, right = values
        if name == "add":
            result = left + right
        elif name == "sub":
            result = left - right
        elif name == "mul":
            result = left * right
        elif name == "div":
            result = left / right.replace(0.0, np.nan)
        elif name == "min":
            result = pd.concat([left, right], axis=1).min(axis=1)
        elif name == "max":
            result = pd.concat([left, right], axis=1).max(axis=1)
        elif name == "pow":
            base = left.abs().clip(lower=0.0, upper=1e6)
            exponent = right.clip(lower=-5.0, upper=5.0)
            result = base.pow(exponent)
        else:
            raise ValueError(f"Unsupported binary function: {name}")
    else:
        raise ValueError(f"Unsupported arity: {arity}")

    expression = f"{name}({', '.join(expressions)})"
    return expression, result.replace([np.inf, -np.inf], np.nan), next_index


def program_factor_series(program: _Program, frame: pd.DataFrame, feature_names: Sequence[str]) -> pd.Series:
    _, factor, next_index = _consume_series(program.program, 0, frame, feature_names)
    if next_index != len(program.program):
        raise ValueError("Program parsing did not consume all nodes.")
    return factor


def program_to_expression(program: _Program, feature_names: Sequence[str]) -> str:
    expression, next_index = _consume_expression(program.program, 0, feature_names)
    if next_index != len(program.program):
        raise ValueError("Program parsing did not consume all nodes.")
    return expression


def augment_frame_with_factors(frame: pd.DataFrame, factors: Mapping[str, pd.Series]) -> pd.DataFrame:
    augmented = frame.copy()
    for name, factor in factors.items():
        augmented[name] = factor.reindex(frame.index)
    return augmented


def score_factor_series(factor: pd.Series, target: pd.Series, expression: str) -> FactorEvaluation:
    aligned = pd.DataFrame({"factor": factor, "target": target}, index=factor.index)
    aligned = aligned.replace([np.inf, -np.inf], np.nan).dropna()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConstantInputWarning)
        daily_ic = aligned.groupby(level=0).apply(
            lambda group: group["factor"].corr(group["target"], method="spearman")
        ).dropna()
    if daily_ic.empty:
        rank_ic = 0.0
        icir = 0.0
    else:
        rank_ic = float(daily_ic.mean())
        ic_std = float(daily_ic.std(ddof=0))
        icir = float(rank_ic / ic_std) if ic_std > 1e-12 else 0.0
    return FactorEvaluation(
        expression=expression,
        factor=aligned["factor"],
        daily_ic=daily_ic,
        rank_ic=rank_ic,
        icir=icir,
    )


def evaluate_program_on_frame(program: _Program, frame: pd.DataFrame, feature_names: Sequence[str]) -> FactorEvaluation:
    expression = program_to_expression(program, feature_names=feature_names)
    factor = program_factor_series(program, frame, feature_names)
    target = build_forward_return(frame)
    return score_factor_series(factor=factor, target=target, expression=expression)


def make_daily_rank_ic_fitness(dates: Sequence[object], wrap: bool = False):
    dates_array = np.asarray(dates)

    def _fitness(y: np.ndarray, y_pred: np.ndarray, sample_weight: np.ndarray | None) -> float:
        values = np.asarray(y, dtype=float)
        predictions = np.asarray(y_pred, dtype=float)
        mask = np.isfinite(values) & np.isfinite(predictions)
        if sample_weight is not None:
            weights = np.asarray(sample_weight, dtype=float)
            mask &= np.isfinite(weights) & (weights > 0)
        if not np.any(mask):
            return 0.0

        if len(dates_array) == len(values):
            used_dates = dates_array
        elif len(values) <= len(dates_array):
            used_dates = dates_array[: len(values)]
        else:
            used_dates = np.resize(dates_array, len(values))

        frame = pd.DataFrame(
            {
                "date": used_dates[mask],
                "factor": predictions[mask],
                "target": values[mask],
            }
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConstantInputWarning)
            daily_ic = frame.groupby("date").apply(
                lambda group: group["factor"].corr(group["target"], method="spearman")
            ).dropna()
        if daily_ic.empty:
            return 0.0
        return float(daily_ic.mean())

    return make_fitness(function=_fitness, greater_is_better=True, wrap=wrap)