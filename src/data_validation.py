"""Data validation module with chainable quality checks and profiling."""

import logging
import pandas as pd

logger = logging.getLogger("data_validation")


class DataValidator:
    """Runs chainable quality checks on a DataFrame. Call .report() for results."""

    def __init__(self, df: pd.DataFrame, stage: str = ""):
        self.df = df
        self.stage = stage
        self.results = []

    def check_no_nulls(self, column: str):
        """Check that a column has no NULL values."""
        null_count = self.df[column].isnull().sum()
        self._add(
            rule=f"'{column}' no nulls",
            passed=null_count == 0,
            detail=f"{null_count} NULL values found",
        )
        return self

    def check_positive_values(self, column: str):
        """Check that all values in a column are > 0."""
        neg_count = (self.df[column] <= 0).sum()
        self._add(
            rule=f"'{column}' positive values",
            passed=neg_count == 0,
            detail=f"{neg_count} zero/negative values found",
        )
        return self

    def check_no_negatives(self, column: str):
        """Check that a column has no negative values (zero is allowed)."""
        neg_count = (self.df[column] < 0).sum()
        self._add(
            rule=f"'{column}' no negatives",
            passed=neg_count == 0,
            detail=f"{neg_count} negative values found",
        )
        return self

    def check_no_duplicates(self, subset: list = None):
        """Check for duplicate rows."""
        dup_count = self.df.duplicated(subset=subset).sum()
        col_info = f"({', '.join(subset)})" if subset else "(all columns)"
        self._add(
            rule=f"No duplicates {col_info}",
            passed=dup_count == 0,
            detail=f"{dup_count} duplicate rows found",
        )
        return self

    def check_date_range(self, column: str, min_date: str, max_date: str):
        """Check that a date column falls within [min_date, max_date]."""
        col = pd.to_datetime(self.df[column], errors="coerce")
        out_of_range = ((col < min_date) | (col > max_date)).sum()
        self._add(
            rule=f"'{column}' date range [{min_date}, {max_date}]",
            passed=out_of_range == 0,
            detail=f"{out_of_range} out-of-range records found",
        )
        return self

    def check_unique(self, column: str):
        """Check that all values in a column are unique."""
        dup_count = self.df[column].duplicated().sum()
        self._add(
            rule=f"'{column}' uniqueness",
            passed=dup_count == 0,
            detail=f"{dup_count} duplicate values found",
        )
        return self

    def check_min_rows(self, min_count: int):
        """Check that the DataFrame has at least min_count rows."""
        actual = len(self.df)
        self._add(
            rule=f"Minimum row count (>= {min_count})",
            passed=actual >= min_count,
            detail=f"Actual row count: {actual}",
        )
        return self

    def check_no_cancelled(self, column: str = "Invoice"):
        """Check that no cancelled invoices (C prefix) are present."""
        cancelled = self.df[column].astype(str).str.startswith("C").sum()
        self._add(
            rule=f"'{column}' no cancelled invoices",
            passed=cancelled == 0,
            detail=f"{cancelled} cancelled invoices found",
        )
        return self

    def check_value_in_set(self, column: str, allowed: set):
        """Check that all values in a column belong to the allowed set."""
        invalid = (~self.df[column].isin(allowed)).sum()
        self._add(
            rule=f"'{column}' valid value set",
            passed=invalid == 0,
            detail=f"{invalid} invalid values found",
        )
        return self

    def _add(self, rule: str, passed: bool, detail: str):
        status = "PASS" if passed else "FAIL"
        logger.info(f"  [{status}] {rule}: {detail}")
        self.results.append(
            {"stage": self.stage, "rule": rule, "status": status, "detail": detail}
        )

    def report(self) -> pd.DataFrame:
        """Return all check results as a DataFrame."""
        df = pd.DataFrame(self.results)
        passed = (df["status"] == "PASS").sum()
        total = len(df)
        failed = total - passed

        print(f"\n{'='*55}")
        print(f"  Data Quality Report: {self.stage}")
        print(f"{'='*55}")
        print(f"  PASS: {passed}/{total}   FAIL: {failed}/{total}")
        print(f"{'='*55}\n")

        if failed > 0:
            failed_rules = df[df["status"] == "FAIL"]["rule"].tolist()
            logger.warning(f"Failed checks: {failed_rules}")

        return df

    def assert_all_pass(self):
        """Raise ValueError if any check failed. Use as a pipeline hard stop."""
        df = pd.DataFrame(self.results)
        failed = df[df["status"] == "FAIL"]
        if not failed.empty:
            raise ValueError(
                f"Data validation failed! "
                f"Failed rules: {failed['rule'].tolist()}"
            )
        logger.info("All validation checks passed.")


def data_quality_profile(df: pd.DataFrame, stage: str = "") -> pd.DataFrame:
    """Generate a column-level quality profile for a DataFrame."""
    profile = pd.DataFrame({
        "column":       df.columns,
        "dtype":        [str(t) for t in df.dtypes],
        "total_rows":   len(df),
        "null_count":   df.isnull().sum().values,
        "null_pct":     (df.isnull().sum() / len(df) * 100).round(2).values,
        "unique":       df.nunique().values,
        "completeness": ((1 - df.isnull().mean()) * 100).round(2).values,
    })

    num_cols = df.select_dtypes(include="number").columns
    profile["min"] = profile["column"].map(
        lambda c: df[c].min() if c in num_cols else "-"
    )
    profile["max"] = profile["column"].map(
        lambda c: df[c].max() if c in num_cols else "-"
    )
    profile["mean"] = profile["column"].map(
        lambda c: round(df[c].mean(), 2) if c in num_cols else "-"
    )

    profile["stage"] = stage
    return profile.reset_index(drop=True)
