# Alpha Factor Mining Sandbox

This repository is organized by functionality for local alpha factor mining.

## Data Access

- Qlib US daily sample data download: done
- Qlib feature loading (`$open/$close/$high/$low/$volume`): done

## Operator Library

- Custom gplearn function set for factor mining: done
- Initial WorldQuant-style operators included: `abs`, `log`, `rank`, `ts_delay_1`, `ts_delta_1`, `ts_mean_5`, `ts_std_5`

## Symbolic Search

- Daily Rank IC / ICIR fitness bridge: done
- gplearn program tree to qlib-style expression translation: done
- Compact end-to-end training demo: done

## Warm Start Demo

- Warm-start continuation demo: done
- Pilot factor reuse as an extra seeded feature: done

## Iterative Search

- Multi-round warm-start execution loop: done
- Top factors persistence to `artifacts/top_factors.json`: done

## Run

1. Sync dependencies:

```bash
uv sync
```

2. Download or refresh the local Qlib sample data:

```bash
python main.py download-data
```

3. Preview a small feature sample:

```bash
python main.py preview-data
```

4. Inspect the custom operator set:

```bash
python main.py inspect-operators
```

5. Run the compact symbolic search demo:

```bash
python main.py search-demo
```

6. Run the warm-start continuation demo:

```bash
python main.py warm-start-demo
```

7. Run the iterative search and persistence workflow:

```bash
python main.py iterate-search
```

The script will:

- Download (or reuse) Qlib US d1 data under `data/qlib/us_data`
- Initialize Qlib locally
- Extract base OHLCV features through `qlib.data.D.features`
- Print a sample, column names, and dataset shape

The operator inspection command prints the custom `function_set` names and arity so you can confirm the gplearn bridge is wired correctly.
The symbolic search demo trains a small SymbolicRegressor with a daily Rank IC fitness, converts the best program into a qlib-style expression, and reports Rank IC / ICIR on the sample frame.
The warm-start demo runs a pilot search, reuses the pilot program as a seeded feature, then continues the same SymbolicRegressor with `warm_start=True`.
The iterative search workflow repeats the warm-start continuation in multiple stages, then scores and persists the Top 20 factor expressions to `artifacts/top_factors.json`.
