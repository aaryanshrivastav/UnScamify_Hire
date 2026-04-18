import pandas as pd
import numpy as np
import joblib
import os
import json
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, 
    roc_auc_score, confusion_matrix, classification_report
)
from app.ml.preprocessing.text_preprocessor import TextPreprocessor

def train_baseline_model():
    """
    Trains a baseline TF-IDF + Logistic Regression fraud detection model.
    """
    # 1. Configuration
    dataset_path = r"D:\project\scamhire\output\working_dataset.csv"
    output_dir = r"D:\project\scamhire\output"
    os.makedirs(output_dir, exist_ok=True)
    
    # 2. Load Dataset
    print(f"Loading dataset from {dataset_path}...")
    df = pd.read_csv(dataset_path)
    
    # 3. Data Preparation
    text_cols = ['title', 'company_profile', 'description', 'requirements', 'benefits']
    for col in text_cols:
        df[col] = df[col].fillna("")
        
    print("Combining text columns...")
    df['combined_text'] = (
        df['title'] + " " + 
        df['company_profile'] + " " + 
        df['description'] + " " + 
        df['requirements'] + " " + 
        df['benefits']
    )
    
    X = df['combined_text']
    y = df['fraudulent']
    
    # 4. Split Data (Stratified)
    print("Performing stratified train/test split (80/20)...")
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    
    # Preprocess text
    preprocessor = TextPreprocessor()
    print("Preprocessing training text...")
    X_train = preprocessor.preprocess_batch(X_train_raw.tolist())
    print("Preprocessing testing text...")
    X_test = preprocessor.preprocess_batch(X_test_raw.tolist())
    
    # 5. Define and Train Pipeline
    print("Defining pipeline (TF-IDF + Logistic Regression)...")
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), max_features=10000, sublinear_tf=True)),
        ('clf', LogisticRegression(C=1.0, class_weight='balanced', random_state=42, max_iter=1000))
    ])
    
    print("Training model...")
    pipeline.fit(X_train, y_train)
    
    # 6. Evaluate
    print("Evaluating model...")
    y_pred = pipeline.predict(X_test)
    y_prob = pipeline.predict_proba(X_test)[:, 1]
    
    metrics = {
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred), 4),
        "recall": round(recall_score(y_test, y_pred), 4),
        "f1": round(f1_score(y_test, y_pred), 4),
        "roc_auc": round(roc_auc_score(y_test, y_prob), 4)
    }
    
    print(f"Metrics: {metrics}")
    
    # 7. Save Artifacts
    # A. Metrics
    metrics_path = os.path.join(output_dir, "text_model_metrics.json")
    with open(metrics_path, 'w') as f:
        json.dump(metrics, f, indent=4)
        
    # B. Pipeline
    model_path = os.path.join(output_dir, "text_model_pipeline.joblib")
    joblib.dump(pipeline, model_path)
    
    # C. Top Terms
    vectorizer = pipeline.named_steps['tfidf']
    classifier = pipeline.named_steps['clf']
    feature_names = vectorizer.get_feature_names_out()
    coefficients = classifier.coef_[0]
    
    top_terms_df = pd.DataFrame({
        'term': feature_names,
        'coefficient': coefficients
    }).sort_values(by='coefficient', ascending=False)
    
    top_terms_path = os.path.join(output_dir, "text_model_top_terms.csv")
    top_terms_df.to_csv(top_terms_path, index=False)
    
    # D. Confusion Matrix
    plt.figure(figsize=(8, 6))
    cm = confusion_matrix(y_test, y_pred)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=['Real', 'Fraud'], yticklabels=['Real', 'Fraud'])
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    plt.title('Confusion Matrix - Baseline Text Model')
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "text_model_confusion_matrix.png"))
    plt.close()
    
    # E. Split Summary
    split_summary = {
        "train_samples": len(y_train),
        "test_samples": len(y_test),
        "train_fraud_rate": round(y_train.mean(), 4),
        "test_fraud_rate": round(y_test.mean(), 4)
    }
    split_summary_path = os.path.join(output_dir, "train_test_split_summary.json")
    with open(split_summary_path, 'w') as f:
        json.dump(split_summary, f, indent=4)
        
    print(f"All artifacts saved to {output_dir}")

def predict_text_risk(text: str) -> float:
    """
    Helper function to load the trained model and predict risk probability for a string.
    """
    model_path = r"D:\project\scamhire\output\text_model_pipeline.joblib"
    if not os.path.exists(model_path):
        raise FileNotFoundError("Model not found. Train it first!")
        
    pipeline = joblib.load(model_path)
    preprocessor = TextPreprocessor()
    processed = preprocessor.preprocess(text)
    
    prob = pipeline.predict_proba([processed])[0][1]
    return round(float(prob), 4)

if __name__ == "__main__":
    train_baseline_model()
    
    # Small test
    test_scam = "Urgent hire for stay at home data entry. Earn $500/day. No experience needed. Contact via Telegram."
    risk = predict_text_risk(test_scam)
    print(f"Test Scam Risk: {risk}")
