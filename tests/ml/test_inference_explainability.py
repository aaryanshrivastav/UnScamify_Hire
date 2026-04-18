import pytest
import os
import joblib
import pandas as pd
from app.ml.services.text_model_service import TextModelService
from app.ml.pipelines.train_text_model import train_model

@pytest.fixture(scope="module")
def trained_service(tmp_path_factory):
    # Setup: Train a quick dummy model so we have a real pipeline to test explainability against.
    tmp_dir = tmp_path_factory.mktemp("models")
    csv_path = tmp_dir / "dummy_train.csv"
    model_path = tmp_dir / "test_explain_model.joblib"
    
    # We construct dataset to strongly associate "telegram" and "__currency__" with spam (label 1)
    data = {
        'text': [
            "Software engineer looking for job", # 0
            "Python developer backend",          # 0
            "Nurse practitioner needed",         # 0
            "URGENT telegram hire now!!",        # 1 -> contains telegram
            "Easy money work from home $5000",   # 1 -> contains $5000 -> __currency__
            "WhatsApp hiring daily pay"          # 1
        ],
        'label': [0, 0, 0, 1, 1, 1]
    }
    pd.DataFrame(data).to_csv(csv_path, index=False)
    
    # Train
    train_model(str(csv_path), str(model_path))
    
    # Init service
    service = TextModelService(str(model_path))
    return service

def test_predict_explainable(trained_service):
    # A text clearly designed to hit the scam features
    text = "Work from home and earn $1000 daily. Contact us on telegram immediately!"
    
    result = trained_service.predict_explainable(text)
    
    assert "error" not in result
    assert "ml_score" in result
    assert "top_features" in result
    
    top_features = result["top_features"]
    
    # We expect some features to be returned
    assert len(top_features) > 0
    
    # We expect "__currency__" or "telegram" to be in the top features because they heavily correlate to label 1 in our dummy dataset
    feature_names = [f["feature"] for f in top_features]
    assert any(feat in feature_names for feat in ["__currency__", "telegram"])
    
    # Ensure structure is correct
    for f in top_features:
        assert isinstance(f["feature"], str)
        assert isinstance(f["contribution_score"], float)
        assert f["contribution_score"] > 0
