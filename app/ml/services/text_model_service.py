import joblib
import json
import os
from typing import Dict, Any, Optional
from app.ml.preprocessing.text_preprocessor import TextPreprocessor

class TextModelService:
    """
    Handles loading the trained text model and making predictions.
    """
    def __init__(self, model_path: str):
        self.models_dir = model_path
        self.registry_path = os.path.join(model_path, "registry.json")
        self.preprocessor = TextPreprocessor()
        self._model = None
        
        if os.path.isfile(model_path):
            self._model = joblib.load(model_path)
        elif os.path.exists(self.registry_path):
            with open(self.registry_path, 'r') as f:
                registry = json.load(f)
            model_file = registry.get("text_model", "text_model.joblib")
            model_path = os.path.join(self.models_dir, model_file)
            
            if os.path.exists(model_path):
                self._model = joblib.load(model_path)
            else:
                print(f"Warning: Primary text model not found at {model_path}.")
        else:
            print(f"Warning: Model registry not found at {self.registry_path}.")

    def predict(self, text: str) -> Dict[str, Any]:
        """
        Returns prediction probability and score.
        """
        if self._model is None:
            return {"error": "Model not loaded", "score": 0.0}

        try:
            processed = self.preprocessor.preprocess(text)
            # Predict probability for class 1 (scam)
            # pipeline.predict_proba returns [[prob_0, prob_1]]
            prob = self._model.predict_proba([processed])[0][1]
            
            return {
                "ml_score": round(float(prob), 4),
                "is_scam": bool(self._model.predict([processed])[0]),
                "confidence": round(float(max(self._model.predict_proba([processed])[0])), 4)
            }
        except Exception as e:
            return {"error": str(e), "score": 0.0}

    def predict_explainable(self, text: str, top_n: int = 5) -> Dict[str, Any]:
        """
        Returns prediction probability, score, and the top features that contributed to the 'scam' classification.
        """
        base_result = self.predict(text)
        if "error" in base_result:
            return base_result
            
        try:
            processed = self.preprocessor.preprocess(text)
            
            # Access vectorizer and classifier from the pipeline
            vectorizer = self._model.named_steps['tfidf']
            classifier = self._model.named_steps['clf']
            
            # Transform the single text string
            tfidf_vector = vectorizer.transform([processed])
            
            # Get the features and coefficients
            feature_names = vectorizer.get_feature_names_out()
            coefficients = classifier.coef_[0]
            
            # Calculate feature contributions: tfidf_value * coefficient
            # tfidf_vector is a sparse matrix, so we get the non-zero elements
            non_zero_indices = tfidf_vector.nonzero()[1]
            
            contributions = []
            for idx in non_zero_indices:
                feature_name = feature_names[idx]
                tfidf_val = tfidf_vector[0, idx]
                coef_val = coefficients[idx]
                contribution = tfidf_val * coef_val
                
                # We are interested in features pushing towards 'scam' (class 1), so positive contribution
                if contribution > 0:
                    contributions.append({
                        "feature": feature_name,
                        "contribution_score": round(float(contribution), 4)
                    })
                    
            # Sort by highest contribution and take top_n
            contributions.sort(key=lambda x: x["contribution_score"], reverse=True)
            top_features = contributions[:top_n]
            
            return {
                "ml_score": base_result["ml_score"],
                "is_scam": base_result["is_scam"],
                "confidence": base_result["confidence"],
                "top_features": top_features
            }
        except Exception as e:
            base_result["error"] = f"Explainability failed: {str(e)}"
            return base_result
