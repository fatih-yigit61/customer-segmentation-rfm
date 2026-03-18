"""
Veri Gizliligi ve Guvenligi yardimci fonksiyonlari.
Hashing, masking, k-anonymity kontrolu.
"""

import hashlib
import pandas as pd
import numpy as np


def hash_customer_id(customer_id, salt: str = 'rfm_project_2024') -> str:
    """
    Musteri ID'sini SHA-256 ile hash'ler.
    Salt eklenerek rainbow table saldirilarindan korunulur.
    """
    if pd.isna(customer_id):
        return None
    raw = f'{salt}:{int(customer_id)}'
    return hashlib.sha256(raw.encode()).hexdigest()[:16]  # 16 karakter yeterli


def mask_customer_id(customer_id) -> str:
    """
    Musteri ID'sini kismi maskeleme ile gizler.
    Ornek: 12345 → ***45
    """
    if pd.isna(customer_id):
        return None
    s = str(int(customer_id))
    return '*' * max(0, len(s) - 2) + s[-2:]


def generalize_monetary(monetary: float,
                         bins=None,
                         labels=None) -> str:
    """
    Monetary degerini aralik gruplarına genellestir (k-anonymity icin).
    """
    if bins is None:
        bins = [0, 100, 500, 1000, 5000, 50000, float('inf')]
    if labels is None:
        labels = ['0-100', '100-500', '500-1K', '1K-5K', '5K-50K', '50K+']
    return pd.cut([monetary], bins=bins, labels=labels, right=False)[0]


def generalize_recency(recency: int,
                        bins=None,
                        labels=None) -> str:
    """
    Recency degerini aralik gruplarına genellestir (k-anonymity icin).
    """
    if bins is None:
        bins = [0, 30, 90, 180, 365, float('inf')]
    if labels is None:
        labels = ['0-30g', '31-90g', '91-180g', '181-365g', '365g+']
    return pd.cut([recency], bins=bins, labels=labels, right=False)[0]


def apply_k_anonymity(df: pd.DataFrame,
                       quasi_identifiers: list,
                       k: int = 5) -> pd.DataFrame:
    """
    Quasi-identifier kombinasyonlarinin her birinin en az k kayita sahip olup
    olmadigini kontrol eder. k'dan az kayit iceren satirlari isaretler.

    Parameters
    ----------
    df                : Veri cercevesi
    quasi_identifiers : Quasi-identifier kolonlari listesi
    k                 : Minimum esik (default=5)

    Returns
    -------
    df kopyasi + 'k_anon_ok' kolonu (True = k kriterini karsilayan grup)
    """
    df = df.copy()
    group_sizes = df.groupby(quasi_identifiers).transform('size')
    df['k_anon_ok'] = group_sizes >= k
    return df


def compute_k_anonymity_stats(df: pd.DataFrame,
                               quasi_identifiers: list,
                               k: int = 5) -> dict:
    """
    K-anonymity istatistiklerini hesaplar ve bir sozluk dondurur.
    """
    df_ann = apply_k_anonymity(df, quasi_identifiers, k)
    total = len(df_ann)
    violating = (~df_ann['k_anon_ok']).sum()

    return {
        'toplam_kayit':         total,
        'k_deger':              k,
        'ihlal_eden_kayit':     violating,
        'ihlal_orani_pct':      round(violating / total * 100, 2),
        'k_karsilayan_kayit':   total - violating,
        'k_karsilayan_pct':     round((total - violating) / total * 100, 2),
    }
