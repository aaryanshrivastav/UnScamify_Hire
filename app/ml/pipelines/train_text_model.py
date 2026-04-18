import pandas as pd
import joblib
import os
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report
from app.ml.preprocessing.text_preprocessor import TextPreprocessor

def train_model(csv_path: str, model_path: str):
    """
    Trains a TF-IDF + Logistic Regression pipeline on labeled job text.
    """
    if not os.path.exists(csv_path):
        print(f"Error: Dataset not found at {csv_path}")
        return

    # 1. Load Data
    df = pd.read_csv(csv_path)
    if 'text' not in df.columns or 'label' not in df.columns:
        print("Error: CSV must contain 'text' and 'label' columns.")
        return

    print(f"Loaded {len(df)} samples.")

    # 2. Preprocessing
    preprocessor = TextPreprocessor()
    print("Preprocessing text...")
    df['processed_text'] = preprocessor.preprocess_batch(df['text'].fillna("").tolist())

    # 3. Split Data
    X_train, X_test, y_train, y_test = train_test_split(
        df['processed_text'], df['label'], test_size=0.2, random_state=42
    )

    # 4. Define Pipeline
    # Using sublinear_tf to handle document length variance
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), max_features=5000, sublinear_tf=True)),
        ('clf', LogisticRegression(C=1.0, class_weight='balanced', max_iter=1000))
    ])

    # 5. Train
    print("Fitting model...")
    pipeline.fit(X_train, y_train)

    # 6. Evaluate
    print("Evaluation Report:")
    y_pred = pipeline.predict(X_test)
    print(classification_report(y_test, y_pred))

    # 7. Save Artifact
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    joblib.dump(pipeline, model_path)
    print(f"Model saved to {model_path}")

if __name__ == "__main__":
    import sys
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    default_output = f"app/ml/models/text_model_v{timestamp}.joblib"
    
    if len(sys.argv) < 2:
        print("Usage: python train_text_model.py <dataset_path> [output_model_path]")
    elif len(sys.argv) == 2:
        train_model(sys.argv[1], default_output)
    else:
        train_model(sys.argv[1], sys.argv[2])
