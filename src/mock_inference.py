"""DUMMY untuk ngetes UI. Ganti ke src.inference kalau punya Role A sudah jadi."""


def predict(df):
    out = df.copy()
    out["segment"] = "Target Menengah"
    out["risk_level"] = "Tinggi"
    out["confidence"] = 0.55
    out["is_borderline"] = True
    out["is_anomaly"] = False
    out["recommendation"] = "[dummy] Eskalasi ke analis."
    insufficient = out["total_bets"] < 10
    out.loc[insufficient, "risk_level"] = "Data belum cukup"
    out.loc[insufficient, ["segment", "confidence", "recommendation"]] = None
    return out