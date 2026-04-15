from __future__ import annotations

import json
from pathlib import Path

from gplearn.genetic import SymbolicRegressor

from factor_bridge import (
    DEFAULT_FIELDS,
    augment_frame_with_factors,
    build_training_frame,
    evaluate_program_on_frame,
    frame_to_xy,
    make_daily_rank_ic_fitness,
    program_factor_series,
    program_to_expression,
)
from operator_library import build_factor_function_set, get_factor_function_names


DEFAULT_ARTIFACTS_DIR = Path("artifacts")


def inspect_factor_function_set() -> None:
    print("[Operators] Building custom gplearn function set ...")
    function_set = build_factor_function_set()
    names = get_factor_function_names(function_set)

    print("[Operators] Function names:")
    for function in function_set:
        arity = getattr(function, "arity", "unknown")
        print(f"  - {function.name} (arity={arity})")

    print(f"[Operators] Total functions: {len(function_set)}")
    print(f"[Operators] Names only: {names}")


def _build_demo_training_frame(provider_dir: Path, end_time: str, max_instruments: int) -> tuple[object, object, list[str], object, object, object]:
    frame, target = build_training_frame(
        provider_uri=str(provider_dir),
        fields=DEFAULT_FIELDS,
        start_time="2020-01-01",
        end_time=end_time,
        max_instruments=max_instruments,
    )
    demo_dates = frame.index.get_level_values(0).unique()[:6]
    demo_instruments = frame.index.get_level_values(-1).unique()[:4]
    demo_mask = frame.index.get_level_values(0).isin(demo_dates) & frame.index.get_level_values(-1).isin(demo_instruments)
    frame = frame.loc[demo_mask]
    target = target.loc[demo_mask]
    feature_names = list(frame.columns)
    x, y, dates = frame_to_xy(frame=frame, target=target)
    return frame, target, feature_names, x, y, dates


def run_symbolic_factor_search(provider_dir: Path) -> None:
    print("[Search] Building a compact training frame ...")
    frame, target, feature_names, x, y, dates = _build_demo_training_frame(
        provider_dir=provider_dir,
        end_time="2020-01-10",
        max_instruments=10,
    )

    print(f"[Search] Samples: {len(frame)}")
    print(f"[Search] Instruments: {frame.index.get_level_values(-1).nunique()}")
    print("[Search] Training SymbolicRegressor with daily Rank IC fitness ...")

    fitness = make_daily_rank_ic_fitness(dates=dates, wrap=False)
    regressor = SymbolicRegressor(
        population_size=12,
        generations=2,
        tournament_size=3,
        function_set=build_factor_function_set(),
        metric=fitness,
        random_state=0,
        verbose=0,
        n_jobs=1,
        parsimony_coefficient=0.001,
    )
    regressor.fit(x, y)

    program = regressor._program
    expression = program_to_expression(program, feature_names=feature_names)
    evaluation = evaluate_program_on_frame(program, frame, feature_names=feature_names)

    print("[Search] Success. Best expression:")
    print(f"  {expression}")
    print(f"[Search] Rank IC: {evaluation.rank_ic:.6f}")
    print(f"[Search] ICIR: {evaluation.icir:.6f}")
    print(f"[Search] Daily IC count: {len(evaluation.daily_ic)}")


def run_warm_start_continuation_demo(provider_dir: Path) -> None:
    print("[Warm Start] Building a continuation training frame ...")
    frame, target, feature_names, x, y, dates = _build_demo_training_frame(
        provider_dir=provider_dir,
        end_time="2020-01-12",
        max_instruments=8,
    )

    print(f"[Warm Start] Base samples: {len(frame)}")
    print(f"[Warm Start] Base instruments: {frame.index.get_level_values(-1).nunique()}")
    print("[Warm Start] Running a pilot search to create a reusable seed factor ...")

    pilot_fitness = make_daily_rank_ic_fitness(dates=dates, wrap=False)
    pilot_regressor = SymbolicRegressor(
        population_size=6,
        generations=1,
        tournament_size=3,
        function_set=build_factor_function_set(),
        metric=pilot_fitness,
        random_state=1,
        verbose=0,
        n_jobs=1,
        parsimony_coefficient=0.001,
    )
    pilot_regressor.fit(x, y)

    pilot_program = pilot_regressor._program
    pilot_expression = program_to_expression(pilot_program, feature_names=feature_names)
    pilot_factor = program_factor_series(pilot_program, frame, feature_names=feature_names)

    seeded_frame = augment_frame_with_factors(frame, {"seed__pilot": pilot_factor})
    seeded_valid_rows = seeded_frame.notna().all(axis=1) & target.notna()
    seeded_frame = seeded_frame.loc[seeded_valid_rows]
    seeded_target = target.loc[seeded_valid_rows]
    seeded_x, seeded_y, seeded_dates = frame_to_xy(frame=seeded_frame, target=seeded_target)

    print("[Warm Start] Pilot expression:")
    print(f"  {pilot_expression}")
    print(f"[Warm Start] Seeded samples: {len(seeded_frame)}")
    print("[Warm Start] Continuing the same regressor with warm_start=True ...")

    warm_fitness = make_daily_rank_ic_fitness(dates=seeded_dates, wrap=False)
    warm_regressor = SymbolicRegressor(
        population_size=6,
        generations=1,
        tournament_size=3,
        function_set=build_factor_function_set(),
        metric=warm_fitness,
        random_state=7,
        verbose=0,
        n_jobs=1,
        parsimony_coefficient=0.001,
        warm_start=True,
        feature_names=list(seeded_frame.columns),
    )
    warm_regressor.fit(seeded_x, seeded_y)
    warm_regressor.generations = 2
    warm_regressor.fit(seeded_x, seeded_y)

    warm_program = warm_regressor._program
    warm_expression = program_to_expression(warm_program, feature_names=list(seeded_frame.columns))
    warm_evaluation = evaluate_program_on_frame(warm_program, seeded_frame, feature_names=list(seeded_frame.columns))

    print("[Warm Start] Success. Best expression:")
    print(f"  {warm_expression}")
    print(f"[Warm Start] Rank IC: {warm_evaluation.rank_ic:.6f}")
    print(f"[Warm Start] ICIR: {warm_evaluation.icir:.6f}")
    print(f"[Warm Start] Daily IC count: {len(warm_evaluation.daily_ic)}")


def _collect_top_factor_records(
    regressor: SymbolicRegressor,
    frame,
    feature_names: list[str],
    limit: int = 20,
) -> list[dict[str, object]]:
    seen_expressions: set[str] = set()
    records: list[dict[str, object]] = []

    for generation_index, generation in enumerate(getattr(regressor, "_programs", []), start=1):
        for program_index, program in enumerate(generation, start=1):
            if program is None:
                continue
            try:
                expression = program_to_expression(program, feature_names=feature_names)
                if expression in seen_expressions:
                    continue
                evaluation = evaluate_program_on_frame(program, frame, feature_names=feature_names)
            except Exception:
                continue

            seen_expressions.add(expression)
            records.append(
                {
                    "generation": generation_index,
                    "program_index": program_index,
                    "expression": expression,
                    "rank_ic": evaluation.rank_ic,
                    "icir": evaluation.icir,
                    "daily_ic_count": len(evaluation.daily_ic),
                    "depth": int(getattr(program, "depth_", 0)),
                    "length": int(getattr(program, "length_", 0)),
                    "raw_fitness": float(getattr(program, "raw_fitness_", 0.0)),
                    "fitness": float(getattr(program, "fitness_", 0.0)),
                }
            )

    records.sort(
        key=lambda item: (
            float(item["rank_ic"]),
            float(item["icir"]),
            float(item["raw_fitness"]),
        ),
        reverse=True,
    )
    return records[:limit]


def _save_top_factor_records(records: list[dict[str, object]], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "top_factors.json"
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, indent=2)
    return output_path


def run_iterative_factor_search(provider_dir: Path, output_dir: Path = DEFAULT_ARTIFACTS_DIR) -> None:
    print("[Iteration] Building the execution frame ...")
    frame, target, feature_names, x, y, dates = _build_demo_training_frame(
        provider_dir=provider_dir,
        end_time="2020-01-12",
        max_instruments=8,
    )

    print(f"[Iteration] Base samples: {len(frame)}")
    print(f"[Iteration] Base instruments: {frame.index.get_level_values(-1).nunique()}")
    print("[Iteration] Running a pilot search and seeding the next stage ...")

    pilot_fitness = make_daily_rank_ic_fitness(dates=dates, wrap=False)
    pilot_regressor = SymbolicRegressor(
        population_size=6,
        generations=1,
        tournament_size=3,
        function_set=build_factor_function_set(),
        metric=pilot_fitness,
        random_state=11,
        verbose=0,
        n_jobs=1,
        parsimony_coefficient=0.001,
    )
    pilot_regressor.fit(x, y)

    pilot_program = pilot_regressor._program
    pilot_expression = program_to_expression(pilot_program, feature_names=feature_names)
    pilot_factor = program_factor_series(pilot_program, frame, feature_names=feature_names)

    seeded_frame = augment_frame_with_factors(frame, {"seed__pilot": pilot_factor})
    seeded_valid_rows = seeded_frame.notna().all(axis=1) & target.notna()
    seeded_frame = seeded_frame.loc[seeded_valid_rows]
    seeded_target = target.loc[seeded_valid_rows]
    seeded_x, seeded_y, seeded_dates = frame_to_xy(frame=seeded_frame, target=seeded_target)
    seeded_feature_names = list(seeded_frame.columns)

    print("[Iteration] Pilot expression:")
    print(f"  {pilot_expression}")
    print(f"[Iteration] Seeded samples: {len(seeded_frame)}")

    fitness = make_daily_rank_ic_fitness(dates=seeded_dates, wrap=False)
    regressor = SymbolicRegressor(
        population_size=8,
        generations=1,
        tournament_size=3,
        function_set=build_factor_function_set(),
        metric=fitness,
        random_state=21,
        verbose=0,
        n_jobs=1,
        parsimony_coefficient=0.001,
        warm_start=True,
        feature_names=seeded_feature_names,
    )

    for generation_limit in (1, 2, 3):
        regressor.generations = generation_limit
        regressor.fit(seeded_x, seeded_y)
        current_program = regressor._program
        current_expression = program_to_expression(current_program, feature_names=seeded_feature_names)
        current_evaluation = evaluate_program_on_frame(current_program, seeded_frame, feature_names=seeded_feature_names)
        print(f"[Iteration] Generation {generation_limit} best expression:")
        print(f"  {current_expression}")
        print(f"[Iteration] Generation {generation_limit} Rank IC: {current_evaluation.rank_ic:.6f}")
        print(f"[Iteration] Generation {generation_limit} ICIR: {current_evaluation.icir:.6f}")

    top_factors = _collect_top_factor_records(regressor, seeded_frame, seeded_feature_names, limit=20)
    output_path = _save_top_factor_records(top_factors, output_dir)

    print(f"[Iteration] Persisted {len(top_factors)} top factors to: {output_path}")
    if top_factors:
        best = top_factors[0]
        print("[Iteration] Best persisted factor:")
        print(f"  {best['expression']}")
        print(f"  Rank IC: {best['rank_ic']:.6f}")
        print(f"  ICIR: {best['icir']:.6f}")