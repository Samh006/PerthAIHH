"""Loading the bundle.

A thin, typed wrapper over a directory of CSVs. It parses dates, keeps the
data dictionary beside the tables, and caches each table on first use so a
scanner sweep does not re-read a 24 MB file eight times.
"""
from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import Iterator

import pandas as pd

DATE_HINTS = ("_date", "date_of_", "datetime", "_expiry")


class Dataset:
    """A directory of CSVs, loaded on demand.

    >>> ds = Dataset("data")
    >>> ds["gas_tests"].shape[0]          # doctest: +SKIP
    11509
    >>> ds.tests.test_type.nunique()      # doctest: +SKIP
    2
    """

    def __init__(self, root: str | Path, parse_dates: bool = True):
        self.root = Path(root)
        if not self.root.is_dir():
            raise FileNotFoundError(f"no such data directory: {self.root}")
        self._cache: dict[str, pd.DataFrame] = {}
        self.parse_dates = parse_dates

    # -- discovery ---------------------------------------------------------

    @cached_property
    def names(self) -> list[str]:
        return sorted(p.stem for p in self.root.glob("*.csv"))

    def __iter__(self) -> Iterator[str]:
        return iter(self.names)

    def __contains__(self, name: str) -> bool:
        return name in self.names

    def __repr__(self) -> str:
        return f"Dataset({str(self.root)!r}, {len(self.names)} tables)"

    # -- access ------------------------------------------------------------

    def __getitem__(self, name: str) -> pd.DataFrame:
        if name not in self._cache:
            path = self.root / f"{name}.csv"
            if not path.exists():
                raise KeyError(f"{name} not in {self.root} (have: {', '.join(self.names)})")
            df = pd.read_csv(path, low_memory=False)
            if self.parse_dates:
                for col in df.columns:
                    # pandas 3 reads text as the "str" dtype, not object, so
                    # checking `dtype == object` alone silently skips parsing
                    is_text = df[col].dtype == object or pd.api.types.is_string_dtype(df[col])
                    if any(h in col for h in DATE_HINTS) and is_text:
                        parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
                        if parsed.notna().sum() >= df[col].notna().sum() * 0.9:
                            df[col] = parsed
            self._cache[name] = df
        return self._cache[name]

    def __getattr__(self, item: str) -> pd.DataFrame:
        # gas_ prefix is implied, so ds.tests works as well as ds["gas_tests"]
        for candidate in (item, f"gas_{item}"):
            try:
                return self[candidate]
            except KeyError:
                continue
        raise AttributeError(item)

    # -- the data dictionary ----------------------------------------------

    @cached_property
    def dictionary(self) -> pd.DataFrame:
        try:
            return self["data_dictionary"]
        except KeyError:
            return pd.DataFrame(columns=["table", "column", "type", "description",
                                         "allowed_values", "blank_pct"])

    def describe(self, table: str, column: str | None = None) -> pd.DataFrame:
        d = self.dictionary
        out = d[d["table"] == f"{table}.csv"]
        return out[out["column"] == column] if column else out

    def blank_rates(self) -> pd.DataFrame:
        """Observed blank rate per column, beside the documented one."""
        rows = []
        for name in self.names:
            if name == "data_dictionary":
                continue
            df = self[name]
            doc = self.dictionary
            doc = doc[doc["table"] == f"{name}.csv"].set_index("column")["blank_pct"]
            for col in df.columns:
                rows.append({
                    "table": name, "column": col,
                    "observed_blank_pct": round(float(df[col].isna().mean() * 100), 1),
                    "documented_blank_pct": float(doc.get(col, float("nan"))),
                })
        out = pd.DataFrame(rows)
        out["disagrees"] = (
            (out["observed_blank_pct"] - out["documented_blank_pct"]).abs() > 1.0
        ) & out["documented_blank_pct"].notna()
        return out

    # -- joins used by more than one scanner ------------------------------

    @cached_property
    def visit_tests(self) -> pd.DataFrame:
        """gas_tests joined to its visit, community and treatment."""
        t = self["gas_tests"]
        v = self["gas_visits"]
        c = self["communities"]
        tr = self["gas_treatment"]
        out = (t.merge(v, on="visit_id", how="left", suffixes=("", "_visit"))
                 .merge(c, on="community_id", how="left", suffixes=("", "_comm"))
                 .merge(tr[["visit_id", "days_to_treatment",
                            "treated_for_gas_skin_infection", "referred_for_follow_up"]],
                        on="visit_id", how="left"))
        out["result"] = out["result_2_if_repeat"].fillna(out["result_1"])
        out["positive"] = out["result"].eq("Strep A detected")
        out["resolved"] = out["result"].isin(["Strep A detected", "Strep A not detected"])
        out["same_day"] = out["days_to_treatment"].eq(0)
        return out

    @cached_property
    def runs(self) -> pd.DataFrame:
        """Analyser runs with a boolean failure flag."""
        r = self["gas_poct_runs"].copy()
        r["failed"] = r["interpretation"].isin(["Invalid", "Indeterminate", "Aborted"])
        return r
