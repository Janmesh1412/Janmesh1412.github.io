from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from .data import FEATURES, load_telemetry
from .config import MODEL_DIR, MODEL_PATH
import joblib

if __name__ == "__main__":
    df = load_telemetry()
    X_train, X_test, y_train, y_test = train_test_split(
        df[FEATURES], df["condition"], test_size=0.2, random_state=42, stratify=df["condition"]
    )
    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(n_estimators=250, max_depth=8, min_samples_leaf=3, class_weight="balanced", random_state=42)),
    ])
    model.fit(X_train, y_train)
    print(classification_report(y_test, model.predict(X_test), zero_division=0))
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"Saved model to {MODEL_PATH}")
