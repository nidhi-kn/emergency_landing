from __future__ import annotations
import argparse
import pickle
from typing import List
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, brier_score_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from . import config
from .weather import parse_metar, FLIGHT_CAT_SCORES

"""
Simple weather model trainer.
- Input: a CSV with at least a 'metar' column, optionally 'label' (VFR/MVFR/IFR/LIFR)
- If no input is provided, creates a small synthetic dataset using crafted METAR samples.
- Trains a LogisticRegression to predict category.
- Saves to data/weather_model.pkl (not currently used by main pipeline; the pipeline uses rules-based scoring).

This file is provided to satisfy the project requirement of a trainable weather classifier.
"""


def features_from_metar(raw: str) -> dict:
    m = parse_metar(raw)
    return {
        "visibility_sm": m.visibility_sm if m.visibility_sm is not None else -1,
        "ceiling_ft": m.ceiling_ft if m.ceiling_ft is not None else -1,
        "wind_speed_kts": m.wind_speed_kts if m.wind_speed_kts is not None else -1,
        "gust_kts": m.gust_kts if m.gust_kts is not None else 0,
        "has_precip": int(m.has_precip),
        "has_thunder": int(m.has_thunder),
    }


def build_df(metars: List[str], labels: List[str] | None = None) -> pd.DataFrame:
    X = [features_from_metar(r) for r in metars]
    df = pd.DataFrame(X)
    if labels:
        df["label"] = labels
    return df


def synthetic_dataset():
    samples = [
        ("KJFK 121651Z 18008KT 10SM FEW050 24/14 A2992 RMK AO2", "VFR"),
        ("KSEA 121653Z 22012KT 6SM BKN025 18/12 A3000 RMK AO2", "MVFR"),
        ("KSFO 121656Z 24020G28KT 2SM OVC007 16/14 A2995 RMK AO2", "IFR"),
        ("KBOS 121700Z 04012KT 1/2SM FG OVC003 13/12 A2988 RMK AO2", "LIFR"),
        ("KDEN 121655Z 30010KT 10SM FEW060 22/02 A3010 RMK AO2", "VFR"),
        ("KORD 121651Z 20015G25KT 4SM -RA BKN020 17/15 A2975 RMK AO2", "MVFR"),
        ("KATL 121652Z 22018G32KT 1SM +RA OVC005 20/19 A2965 RMK AO2", "IFR"),
        ("KIAH 121653Z 17010KT 3/4SM TSRA OVC004 23/22 A2958 RMK AO2", "LIFR"),
    ]
    metars, labels = zip(*samples)
    return list(metars), list(labels)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-csv", help="CSV with 'metar' or 'raw' and optional 'label' columns")
    ap.add_argument("--model", choices=["logreg","rf","gb","ensemble"], default="ensemble",
                    help="Model type: Logistic Regression, Random Forest, Gradient Boosting, or soft-voting ensemble")
    ap.add_argument("--calibrate", action="store_true", help="Apply probability calibration (sigmoid)")
    args = ap.parse_args()

    if args.input_csv:
        df_in = pd.read_csv(args.input_csv)
        text_col = "raw" if "raw" in df_in.columns else ("metar" if "metar" in df_in.columns else None)
        if text_col is None:
            raise ValueError("input CSV must contain 'raw' or 'metar' column")
        metars = df_in[text_col].astype(str).tolist()
        labels = df_in["label"].astype(str).tolist() if "label" in df_in.columns else None
    else:
        metars, labels = synthetic_dataset()

    df = build_df(metars, labels)
    if "label" not in df.columns:
        # If labels missing, derive via rules categorization
        from weather import categorize_flight_rules
        df["label"] = [
            categorize_flight_rules(v if v != -1 else None, c if c != -1 else None)
            for v, c in zip(df["visibility_sm"], df["ceiling_ft"])
        ]

    # Drop rows with missing critical features or UNKNOWN labels to avoid training on noise
    df = df[(df["visibility_sm"] != -1) | (df["ceiling_ft"] != -1)].copy()
    df = df[df["label"].isin(["VFR","MVFR","IFR","LIFR"])].copy()

    X = df[["visibility_sm","ceiling_ft","wind_speed_kts","gust_kts","has_precip","has_thunder"]].values
    y = df["label"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=config.RANDOM_STATE, stratify=y if len(set(y))>1 else None
    )

    # Define models
    logreg = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000, multi_class="ovr", class_weight="balanced", n_jobs=None)),
    ])
    rf = RandomForestClassifier(
        n_estimators=300,
        max_depth=None,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=config.RANDOM_STATE,
    )
    gb = GradientBoostingClassifier(random_state=config.RANDOM_STATE)

    if args.model == "logreg":
        model = logreg
    elif args.model == "rf":
        model = rf
    elif args.model == "gb":
        model = gb
    else:
        # Soft voting ensemble
        model = VotingClassifier(
            estimators=[("lr", logreg), ("rf", rf), ("gb", gb)],
            voting="soft",
            weights=[2, 2, 1],
            n_jobs=-1,
        )

    if args.calibrate:
        # Wrap in calibration for better probability estimates used downstream
        model = CalibratedClassifierCV(model, method="sigmoid", cv=3)

    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    print(classification_report(y_test, y_pred))
    # Optional: Brier score using probabilities if available
    try:
        proba = model.predict_proba(X_test)
        # Map to one-vs-rest Brier (macro)
        import numpy as np
        classes = sorted(list(set(y)))
        y_bin = np.zeros((len(y_test), len(classes)))
        class_to_idx = {c:i for i,c in enumerate(classes)}
        for i, lab in enumerate(y_test):
            y_bin[i, class_to_idx[lab]] = 1
        brier = np.mean([brier_score_loss(y_bin[:,i], proba[:,i]) for i in range(len(classes))])
        print(f"Macro Brier score: {brier:.4f}")
    except Exception:
        pass

    with open(config.MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    print(f"Saved model to {config.MODEL_PATH}")


if __name__ == "__main__":
    main()
