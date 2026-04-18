import pytest
import os
import json
import joblib
from app.ml.services.meta_model_service import MetaModelService
from app.ml.pipelines.train_meta_model import train_meta_model

def test_meta_model_registry_loading(tmp_path):
    # 1. Create a dummy registry and model
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    
    registry_path = models_dir / "registry.json"
    model_name = "test_meta_v1.joblib"
    model_path = models_dir / model_name
    
    # Train a real model to the test path
    train_meta_model(str(model_path))
    
    registry_data = {
        "text_model": "text_v1.joblib",
        "meta_model": model_name
    }
    with open(registry_path, 'w') as f:
        json.dump(registry_data, f)
        
    # 2. Load service
    service = MetaModelService(str(models_dir))
    
    # 3. Verify
    assert service._model is not None
    assert service.registry_path == str(registry_path)
    # Check that it didn't use fallback
    res = service.predict_final_risk(url_score=0.9, text_ml_score=0.9)
    assert res["method"].startswith("meta_model_v")
    assert res["method"] != "simple_mean_fallback"

def test_model_registry_missing_file_fallback(tmp_path):
    # Test fallback behavior when registry exists but model file is missing
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    
    registry_path = models_dir / "registry.json"
    registry_data = {"meta_model": "missing.joblib"}
    with open(registry_path, 'w') as f:
        json.dump(registry_data, f)
        
    service = MetaModelService(str(models_dir))
    res = service.predict_final_risk(url_score=1.0)
    assert res["method"] == "simple_mean_fallback"
