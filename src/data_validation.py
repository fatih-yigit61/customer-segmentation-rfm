"""
Veri dogrulama modulu.
Assertion-bazli kontroller ile temizlenmis verinin
beklenen kalite standartlarini karsiladigini dogrular.
"""

import logging
import pandas as pd

logger = logging.getLogger("data_validation")


class DataValidator:
    """
    DataFrame uzerinde zincirleme (chained) kalite kontrolleri calistirir.
    Her kontrol sonucu results listesine eklenir.
    Rapor icin .report() metodunu cagir.
    """

    def __init__(self, df: pd.DataFrame, stage: str = ""):
        self.df = df
        self.stage = stage
        self.results = []

    # ─────────────────────────────────────────
    # Kontrol Metodlari
    # ─────────────────────────────────────────

    def check_no_nulls(self, column: str):
        """Sutunda NULL deger olmadigini kontrol eder."""
        null_count = self.df[column].isnull().sum()
        self._add(
            rule=f"'{column}' NULL kontrolu",
            passed=null_count == 0,
            detail=f"{null_count} NULL deger bulundu",
        )
        return self

    def check_positive_values(self, column: str):
        """Sutundaki tum degerlerin > 0 olduğunu kontrol eder."""
        neg_count = (self.df[column] <= 0).sum()
        self._add(
            rule=f"'{column}' pozitif deger kontrolu",
            passed=neg_count == 0,
            detail=f"{neg_count} sifir/negatif deger bulundu",
        )
        return self

    def check_no_negatives(self, column: str):
        """Sutunda negatif deger olmadigini kontrol eder (0 kabul edilir)."""
        neg_count = (self.df[column] < 0).sum()
        self._add(
            rule=f"'{column}' negatif deger kontrolu",
            passed=neg_count == 0,
            detail=f"{neg_count} negatif deger bulundu",
        )
        return self

    def check_no_duplicates(self, subset: list = None):
        """Duplike satirlarin olmadigini kontrol eder."""
        dup_count = self.df.duplicated(subset=subset).sum()
        col_info = f"({', '.join(subset)})" if subset else "(tum sutunlar)"
        self._add(
            rule=f"Duplike kontrol {col_info}",
            passed=dup_count == 0,
            detail=f"{dup_count} duplike satir bulundu",
        )
        return self

    def check_date_range(self, column: str, min_date: str, max_date: str):
        """Tarih sutununun belirtilen aralikta olduğunu kontrol eder."""
        col = pd.to_datetime(self.df[column], errors="coerce")
        out_of_range = ((col < min_date) | (col > max_date)).sum()
        self._add(
            rule=f"'{column}' tarih araligi [{min_date}, {max_date}]",
            passed=out_of_range == 0,
            detail=f"{out_of_range} aralik-disi kayit bulundu",
        )
        return self

    def check_unique(self, column: str):
        """Sutundaki degerlerin benzersiz olduğunu kontrol eder."""
        dup_count = self.df[column].duplicated().sum()
        self._add(
            rule=f"'{column}' benzersizlik kontrolu",
            passed=dup_count == 0,
            detail=f"{dup_count} tekrarlayan deger bulundu",
        )
        return self

    def check_min_rows(self, min_count: int):
        """DataFrame'in belirtilen minimum satir sayisina sahip olduğunu kontrol eder."""
        actual = len(self.df)
        self._add(
            rule=f"Minimum satir sayisi (>= {min_count})",
            passed=actual >= min_count,
            detail=f"Mevcut satir sayisi: {actual}",
        )
        return self

    def check_no_cancelled(self, column: str = "Invoice"):
        """Iptal faturalarin (C prefix) bulunmadigini kontrol eder."""
        cancelled = self.df[column].astype(str).str.startswith("C").sum()
        self._add(
            rule=f"'{column}' iptal fatura kontrolu",
            passed=cancelled == 0,
            detail=f"{cancelled} iptal fatura bulundu",
        )
        return self

    def check_value_in_set(self, column: str, allowed: set):
        """Sutundaki degerlerin izin verilen kumede olduğunu kontrol eder."""
        invalid = (~self.df[column].isin(allowed)).sum()
        self._add(
            rule=f"'{column}' gecerli deger kumesi kontrolu",
            passed=invalid == 0,
            detail=f"{invalid} gecersiz deger bulundu",
        )
        return self

    # ─────────────────────────────────────────
    # Raporlama
    # ─────────────────────────────────────────

    def _add(self, rule: str, passed: bool, detail: str):
        """Kontrol sonucunu ic listeye ekler ve loglar."""
        status = "PASS" if passed else "FAIL"
        logger.info(f"  [{status}] {rule}: {detail}")
        self.results.append(
            {"stage": self.stage, "rule": rule, "status": status, "detail": detail}
        )

    def report(self) -> pd.DataFrame:
        """Tum kontrol sonuclarini DataFrame olarak dondurur."""
        df = pd.DataFrame(self.results)
        passed = (df["status"] == "PASS").sum()
        total = len(df)
        failed = total - passed

        print(f"\n{'='*55}")
        print(f"  Veri Kalite Raporu: {self.stage}")
        print(f"{'='*55}")
        print(f"  PASS: {passed}/{total}   FAIL: {failed}/{total}")
        print(f"{'='*55}\n")

        if failed > 0:
            failed_rules = df[df["status"] == "FAIL"]["rule"].tolist()
            logger.warning(f"Basarisiz kontroller: {failed_rules}")

        return df

    def assert_all_pass(self):
        """
        Herhangi bir kontrol basarisiz olursa ValueError firlatir.
        Pipeline'da hard stop icin kullanilir.
        """
        df = pd.DataFrame(self.results)
        failed = df[df["status"] == "FAIL"]
        if not failed.empty:
            raise ValueError(
                f"Veri dogrulama basarisiz! "
                f"Basarisiz kurallar: {failed['rule'].tolist()}"
            )
        logger.info("Tum dogrulama kontrolleri basarili.")


def data_quality_profile(df: pd.DataFrame, stage: str = "") -> pd.DataFrame:
    """
    DataFrame icin sutun bazli kalite profili olusturur.
    Temizleme oncesi ve sonrasi karsilastirma icin kullanilir.

    Returns:
        Her sutun icin null orani, benzersiz deger, min/max/ortalama iceren DataFrame.
    """
    profile = pd.DataFrame({
        "sutun":          df.columns,
        "dtype":          [str(t) for t in df.dtypes],
        "toplam_satir":   len(df),
        "null_sayisi":    df.isnull().sum().values,
        "null_pct":       (df.isnull().sum() / len(df) * 100).round(2).values,
        "benzersiz":      df.nunique().values,
        "doluluk_pct":    ((1 - df.isnull().mean()) * 100).round(2).values,
    })

    # Numerik sutunlar icin ek istatistikler
    num_cols = df.select_dtypes(include="number").columns
    profile["min"] = profile["sutun"].map(
        lambda c: df[c].min() if c in num_cols else "-"
    )
    profile["max"] = profile["sutun"].map(
        lambda c: df[c].max() if c in num_cols else "-"
    )
    profile["ortalama"] = profile["sutun"].map(
        lambda c: round(df[c].mean(), 2) if c in num_cols else "-"
    )

    profile["stage"] = stage
    return profile.reset_index(drop=True)
