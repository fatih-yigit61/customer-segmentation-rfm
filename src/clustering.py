"""
Kumeleme (Clustering) yardimci fonksiyonlari.
K-Means ve Hierarchical Clustering, metrik hesaplama ve segment isimlendirme.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score
from sklearn.preprocessing import StandardScaler
import warnings

warnings.filterwarnings('ignore', category=FutureWarning)


def winsorize(series: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    """Serinin alt ve ust persentillerini kirparak outlier etkisini azaltir."""
    lo = series.quantile(lower)
    hi = series.quantile(upper)
    return series.clip(lo, hi)


def log1p_transform(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    """Secili sutunlara log1p donusumu uygular."""
    df = df.copy()
    for col in cols:
        df[col] = np.log1p(df[col])
    return df


def scale_features(df: pd.DataFrame, feature_cols: list):
    """
    StandardScaler ile ozellikleri olcekler.

    Returns
    -------
    df_scaled : pd.DataFrame  — olceklenmis DataFrame
    scaler    : StandardScaler — geri donusum icin
    """
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[feature_cols])
    df_scaled = pd.DataFrame(X_scaled, columns=feature_cols, index=df.index)
    return df_scaled, scaler


def compute_elbow_metrics(X: np.ndarray, k_range, random_state: int = 42) -> pd.DataFrame:
    """
    Verilen k araliginda K-Means calistirip Elbow (inertia),
    Silhouette, Davies-Bouldin ve Calinski-Harabasz skorlarini hesaplar.
    """
    results = []
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        labels = km.fit_predict(X)
        results.append({
            'k':          k,
            'inertia':    km.inertia_,
            'silhouette': silhouette_score(X, labels),
            'davies_bouldin': davies_bouldin_score(X, labels),
            'calinski_harabasz': calinski_harabasz_score(X, labels),
        })
    return pd.DataFrame(results)


def fit_kmeans(X: np.ndarray, k: int, random_state: int = 42) -> tuple:
    """K-Means uygular. (model, labels) dondurur."""
    km = KMeans(n_clusters=k, random_state=random_state, n_init=10)
    labels = km.fit_predict(X)
    return km, labels


def fit_hierarchical(X: np.ndarray, k: int, linkage: str = 'ward') -> np.ndarray:
    """Hierarchical (Agglomerative) Clustering uygular. labels dondurur."""
    hc = AgglomerativeClustering(n_clusters=k, linkage=linkage)
    return hc.fit_predict(X)


def evaluate_clustering(X: np.ndarray, labels: np.ndarray, method: str = '') -> dict:
    """Verilen etiketler icin uç kumeleme metrigini hesaplar."""
    return {
        'method':       method,
        'silhouette':   round(silhouette_score(X, labels), 4),
        'davies_bouldin': round(davies_bouldin_score(X, labels), 4),
        'calinski_harabasz': round(calinski_harabasz_score(X, labels), 2),
    }


def name_segments(rfm_with_labels: pd.DataFrame,
                  rfm_cols: list = None) -> pd.DataFrame:
    """
    Kume merkezleri (recency, frequency, monetary) bazinda
    her kume icin anlamli bir segment ismi atar.

    Recency dusuk + Frequency/Monetary yuksek  → Champions
    Recency dusuk + Frequency yuksek            → Loyal Customers
    Recency orta  + Frequency/Monetary orta     → Potential Loyalist
    Recency yuksek + Frequency yuksek           → At Risk
    Recency yuksek + Frequency dusuk            → Hibernating
    Recency cok yuksek                          → Lost
    """
    if rfm_cols is None:
        rfm_cols = ['recency', 'frequency', 'monetary']

    cluster_col = 'cluster'
    df = rfm_with_labels.copy()

    cluster_stats = df.groupby(cluster_col)[rfm_cols].mean()

    # Recency: dusuk = iyi, Frequency+Monetary: yuksek = iyi
    # Normalize 0-1 arasi
    norm = (cluster_stats - cluster_stats.min()) / (cluster_stats.max() - cluster_stats.min() + 1e-9)

    # RFM skor (recency ters)
    norm['rfm_score'] = (1 - norm['recency']) * 0.4 + norm['frequency'] * 0.3 + norm['monetary'] * 0.3
    norm = norm.sort_values('rfm_score', ascending=False)

    segment_names = [
        'Champions',
        'Loyal Customers',
        'Potential Loyalist',
        'At Risk',
        'Hibernating',
        'Lost',
    ]

    n_clusters = len(cluster_stats)
    names_to_use = segment_names[:n_clusters]

    segment_map = dict(zip(norm.index, names_to_use))
    df['segment'] = df[cluster_col].map(segment_map)

    return df, segment_map
