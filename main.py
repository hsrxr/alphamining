from __future__ import annotations

import argparse
from pathlib import Path

from factor_search import (
    inspect_factor_function_set,
    run_iterative_factor_search,
    run_symbolic_factor_search,
    run_warm_start_continuation_demo,
)
from qlib_data import download_us_sample_data, load_market_feature_frame


DEFAULT_QLIB_DATA_DIR = Path("data") / "qlib" / "us_data"


def preview_market_data(provider_dir: Path) -> None:
    print(f"[Data] Loading features from: {provider_dir}")
    features = load_market_feature_frame(provider_uri=provider_dir)
    print("[Data] Feature sample:")
    print(features.head(5))
    print(f"[Data] Columns: {list(features.columns)}")
    print(f"[Data] Shape: {features.shape}")


def download_market_data(target_dir: Path) -> None:
    print(f"[Data] Downloading/reusing Qlib US sample data into: {target_dir}")
    data_dir = download_us_sample_data(target_dir=target_dir)
    print(f"[Data] Ready at: {data_dir}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Alpha factor mining sandbox")
    shared_options = argparse.ArgumentParser(add_help=False)
    shared_options.add_argument(
        "--qlib-data-dir",
        type=Path,
        default=DEFAULT_QLIB_DATA_DIR,
        help="Local directory for Qlib data.",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("download-data", parents=[shared_options], help="Download or refresh the local Qlib sample data.")
    subparsers.add_parser("preview-data", parents=[shared_options], help="Load and print a small Qlib feature sample.")
    subparsers.add_parser("inspect-operators", parents=[shared_options], help="Print the custom gplearn function set.")
    subparsers.add_parser("search-demo", parents=[shared_options], help="Run a compact symbolic factor search demo.")
    subparsers.add_parser("warm-start-demo", parents=[shared_options], help="Run the warm-start continuation demo.")
    subparsers.add_parser("iterate-search", parents=[shared_options], help="Run the iterative search loop and persist top factors.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "download-data":
        download_market_data(target_dir=args.qlib_data_dir)
    elif args.command == "preview-data":
        preview_market_data(provider_dir=args.qlib_data_dir)
    elif args.command == "inspect-operators":
        inspect_factor_function_set()
    elif args.command == "search-demo":
        run_symbolic_factor_search(provider_dir=args.qlib_data_dir)
    elif args.command == "warm-start-demo":
        run_warm_start_continuation_demo(provider_dir=args.qlib_data_dir)
    elif args.command == "iterate-search":
        run_iterative_factor_search(provider_dir=args.qlib_data_dir)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
