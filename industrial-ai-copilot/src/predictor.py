import joblib
import pandas as pd
from .config import MODEL_PATH, MODEL_DIR
from .data import FEATURES, load_telemetry

def train_and_save_model():
    df = load_telemetry()
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=250, max_depth=8, min_samples_leaf=3,
            class_weight="balanced", random_state=42
        )),
    ])
    model.fit(df[FEATURES], df["condition"])
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    return model

def load_model():
    return joblib.load(MODEL_PATH) if MODEL_PATH.exists() else train_and_save_model()

def predict_condition(values: dict) -> dict:
    model = load_model()
    row = pd.DataFrame([{name: float(values[name]) for name in FEATURES}])
    probabilities = model.predict_proba(row)[0]
    classes = list(model.classes_)
    probability_map = {str(k): float(v) for k, v in zip(classes, probabilities)}
    prediction = str(classes[int(probabilities.argmax())])
    risk = 1.0 - probability_map.get("Normal", 0.0)
    return {
        "condition": prediction,
        "risk_score": round(risk * 100, 1),
        "probabilities": probability_map,
        "recommendation": maintenance_recommendation(prediction),
    }

def maintenance_recommendation(condition: str) -> str:
    if condition == "Critical":
        return "Escalate for engineering review. Follow site safety procedures and verify sensor quality before intervention."
    if condition == "Warning":
        return "Schedule an inspection, review recent trends, and compare readings with equipment-specific limits."
    return "Continue routine monitoring and follow the approved preventive-maintenance schedule."
