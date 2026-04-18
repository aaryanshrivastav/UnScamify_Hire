import pytest
import os
import joblib
from app.ml.pipelines.train_meta_model import train_meta_model
from app.ml.services.meta_model_service import MetaModelService

@pytest.fixture(scope="module")
def trained_meta_service(tmp_path_factory):
    # Setup: Train a quick synthetic meta model
    tmp_dir = tmp_path_factory.mktemp("models")
    model_path = tmp_dir / "meta_model_test.joblib"
    
    train_meta_model(str(model_path))
    
    service = MetaModelService(str(model_path))
    return service

def test_meta_model_prediction_logic(trained_meta_service):
    # High risk case: All sub-scores are high
    res_high = trained_meta_service.predict_final_risk(
        url_score=0.9, text_rule_score=0.8, text_ml_score=0.9, 
        entity_score=0.9, company_score=0.9
    )
    assert res_high["final_score"] > 0.7
    assert res_high["is_scam"] is True
    assert "meta_model_v" in res_high["method"]

    # Low risk case: All sub-scores are low
    res_low = trained_meta_service.predict_final_risk(
        url_score=0.1, text_rule_score=0.1, text_ml_score=0.2, 
        entity_score=0.1, company_score=0.1
    )
    assert res_low["final_score"] < 0.3
    assert res_low["is_scam"] is False

def test_meta_model_fallback():
    # Service with missing model should fallback to mean
    service = MetaModelService("ghost_model.joblib")
    res = service.predict_final_risk(url_score=1.0, text_ml_score=1.0)
    
    # 5 scores: [1.0, 0, 1.0, 0, 0] / 5 = 0.4
    assert res["final_score"] == 0.4
    assert res["method"] == "simple_mean_fallback"
