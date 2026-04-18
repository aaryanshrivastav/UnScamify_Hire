import pytest
import pandas as pd
import os
import joblib
from app.ml.pipelines.train_text_model import train_model
from app.ml.services.text_model_service import TextModelService

def test_training_and_inference_smoke(tmp_path):
    # 1. Create a dummy dataset
    data = {
        'text': [
            "Software engineer at Google",
            "Python developer job",
            "Senior backend role",
            "URGENT telegram hire now!!",
            "Easy money work from home cashapp",
            "WhatsApp hiring daily pay"
        ],
        'label': [0, 0, 0, 1, 1, 1]
    }
    csv_path = tmp_path / "dummy_data.csv"
    pd.DataFrame(data).to_csv(csv_path, index=False)
    
    model_path = tmp_path / "test_model_v1.joblib"
    
    # 2. Run Training
    train_model(str(csv_path), str(model_path))
    
    # 3. Verify Artifact exists
    assert os.path.exists(model_path)
    
    # 4. Verify Inference Service
    service = TextModelService(str(model_path))
    result = service.predict("Earn money via telegram now")
    
    assert "ml_score" in result
    assert result["ml_score"] > 0.4 # Should be high for these keywords
    assert result["is_scam"] is True

def test_service_no_model():
    service = TextModelService("non_existent_model.joblib")
    result = service.predict("test")
    assert "error" in result
