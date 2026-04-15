from __future__ import annotations

from pathlib import Path

import qlib
from qlib.constant import REG_US
from qlib.data import D
from qlib.tests.data import GetData

from factor_bridge import DEFAULT_FIELDS


def download_us_sample_data(target_dir: Path, exists_skip: bool = True) -> Path:
    target_dir = target_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    downloader = GetData()
    downloader.qlib_data(
        target_dir=str(target_dir),
        region=REG_US,
        interval="1d",
        exists_skip=exists_skip,
    )
    return target_dir


def load_market_feature_frame(
    provider_uri: Path,
    market: str = "all",
    start_time: str = "2020-01-01",
    end_time: str = "2020-03-31",
) -> object:
    qlib.init(provider_uri=str(provider_uri.resolve()), region=REG_US)
    instruments = {"market": market, "filter_pipe": []}
    return D.features(
        instruments=instruments,
        fields=DEFAULT_FIELDS,
        start_time=start_time,
        end_time=end_time,
        freq="day",
    )