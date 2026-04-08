"""Data privacy and security utilities: hashing, masking, k-anonymity."""

import hashlib
import pandas as pd
import numpy as np


def hash_customer_id(customer_id, salt: str = 'rfm_project_2024') -> str:
    """Hash a customer ID using SHA-256 with salt to prevent rainbow table attacks."""
    if pd.isna(customer_id):
        return None
    raw = f'{salt}:{int(customer_id)}'
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def mask_customer_id(customer_id) -> str:
    """Partially mask a customer ID. Example: 12345 -> ***45"""
    if pd.isna(customer_id):
        return None
    s = str(int(customer_id))
    return '*' * max(0, len(s) - 2) + s[-2:]


def generalize_monetary(monetary: float, bins=None, labels=None) -> str:
    """Generalize monetary values into range buckets for k-anonymity."""
    if bins is None:
        bins = [0, 100, 500, 1000, 5000, 50000, float('inf')]
    if labels is None:
        labels = ['0-100', '100-500', '500-1K', '1K-5K', '5K-50K', '50K+']
    return pd.cut([monetary], bins=bins, labels=labels, right=False)[0]


def generalize_recency(recency: int, bins=None, labels=None) -> str:
    """Generalize recency values into range buckets for k-anonymity."""
    if bins is None:
        bins = [0, 30, 90, 180, 365, float('inf')]
    if labels is None:
        labels = ['0-30d', '31-90d', '91-180d', '181-365d', '365d+']
    return pd.cut([recency], bins=bins, labels=labels, right=False)[0]


def apply_k_anonymity(df: pd.DataFrame, quasi_identifiers: list, k: int = 5) -> pd.DataFrame:
    """Check k-anonymity for quasi-identifier combinations. Adds 'k_anon_ok' column."""
    df = df.copy()
    group_sizes = df.groupby(quasi_identifiers).transform('size')
    df['k_anon_ok'] = group_sizes >= k
    return df


def compute_k_anonymity_stats(df: pd.DataFrame, quasi_identifiers: list, k: int = 5) -> dict:
    """Compute k-anonymity statistics and return as a dict."""
    df_ann = apply_k_anonymity(df, quasi_identifiers, k)
    total = len(df_ann)
    violating = (~df_ann['k_anon_ok']).sum()

    return {
        'total_records':     total,
        'k_value':           k,
        'violating_records': violating,
        'violation_pct':     round(violating / total * 100, 2),
        'compliant_records': total - violating,
        'compliant_pct':     round((total - violating) / total * 100, 2),
    }
