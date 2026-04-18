import joblib
import json
import os
import numpy as np
from typing import Dict, Any, List, Optional

class MetaModelService:
    """
    Service for the final risk aggregation model.
    """
    def __init__(self, model_path: str):
        self.models_dir = model_path
        self.registry_path = os.path.join(model_path, "registry.json")
        self._bundle = None
        self._model = None
        
        if os.path.isfile(model_path):
            self._bundle = joblib.load(model_path)
            self._model = self._bundle.get("model")
        elif os.path.exists(self.registry_path):
            with open(self.registry_path, 'r') as f:
                registry = json.load(f)
            model_file = registry.get("meta_model", "meta_model.joblib")
            model_path = os.path.join(self.models_dir, model_file)
            
            if os.path.exists(model_path):
                self._bundle = joblib.load(model_path)
                self._model = self._bundle.get("model")
            else:
                print(f"Warning: Meta-model not found at {model_path}.")
        else:
            print(f"Warning: Model registry not found at {self.registry_path}.")

    def predict_final_risk(self, 
                           url_score: float = 0.0, 
                           text_rule_score: float = 0.0, 
                           text_ml_score: float = 0.0, 
                           entity_score: float = 0.0, 
                           company_score: float = 0.0,
                           available_features: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Aggregates sub-scores into a final fraud probability [0-1].
        """
        if self._model is None:
            # Fallback to simple mean if model is missing
            scores_map = {
                "url": url_score,
                "text_rule": text_rule_score,
                "text_ml": text_ml_score,
                "entity": entity_score,
                "company": company_score,
            }
            if available_features:
                scores = [scores_map[key] for key in available_features if key in scores_map]
            else:
                scores = list(scores_map.values())
            if not scores:
                scores = [0.0]
            return {
                "final_score": round(sum(scores) / len(scores), 4),
                "is_scam": sum(scores) / len(scores) > 0.5,
                "method": "simple_mean_fallback"
            }

        try:
            # Prepare feature vector in exact order
            features = np.array([[
                url_score, 
                text_rule_score, 
                text_ml_score, 
                entity_score, 
                company_score
            ]])
            
            prob = self._model.predict_proba(features)[0][1]
            label = self._model.predict(features)[0]
            
            return {
                "final_score": round(float(prob), 4),
                "is_scam": bool(label),
                "method": f"meta_model_v{self._bundle.get('version', 'unknown')}"
            }
        except Exception as e:
            return {"error": str(e), "final_score": 0.0}
