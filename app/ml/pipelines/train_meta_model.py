import pandas as pd
import numpy as np
import joblib
import os
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

def generate_synthetic_data(samples=500):
    """
    Generates synthetic scoring data to bootstrap the meta-model.
    Logic: High scores in multiple categories = Scam.
    """
    np.random.seed(42)
    # Features: [url, text_rule, text_ml, entity, company]
    X = np.random.uniform(0, 1, (samples, 5))
    
    # Simple heuristic for labels:
    # Weighted sum + some noise
    # Weights: TextML(0.3), Entity(0.3), Company(0.2), TextRule(0.1), URL(0.1)
    weights = np.array([0.1, 0.1, 0.3, 0.3, 0.2])
    score = np.dot(X, weights) + np.random.normal(0, 0.05, samples)
    
    # Label as scam if combined weighted score > 0.4
    y = (score > 0.4).astype(int)
    
    return X, y

def train_meta_model(output_path: str, data_path: str = None):
    """
    Trains the Logistic Regression meta-aggregator.
    """
    if data_path and os.path.exists(data_path):
        df = pd.read_csv(data_path)
        X = df[['url_score', 'text_rule_score', 'text_ml_score', 'entity_score', 'company_score']].values
        y = df['label'].values
        print(f"Loaded {len(df)} samples from {data_path}")
    else:
        print("No training data provided. Generating synthetic bootstrap data...")
        X, y = generate_synthetic_data()
        print(f"Generated {len(X)} synthetic samples.")

    # Train
    model = LogisticRegression(C=1.0, class_weight='balanced')
    model.fit(X, y)

    # Evaluate
    y_pred = model.predict(X)
    print("Meta-Model Evaluation (Training Set):")
    print(classification_report(y, y_pred))
    print(f"Coefficients: {model.coef_}")

    # Save
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    meta_bundle = {
        "model": model,
        "features": ['url_score', 'text_rule_score', 'text_ml_score', 'entity_score', 'company_score'],
        "version": "1.0.0"
    }
    joblib.dump(meta_bundle, output_path)
    print(f"Meta-model saved to {output_path}")

if __name__ == "__main__":
    import sys
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = f"app/ml/models/meta_model_v{timestamp}.joblib"
    
    data = sys.argv[1] if len(sys.argv) > 1 else None
    train_meta_model(output, data)
