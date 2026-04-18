import pandas as pd
import os
from sqlmodel import Session, create_engine, select
from app.models.feedback import Feedback
from app.models.case import Case
from app.models.audit import EvaluationInput, EvaluationScore

# Update with your DB URL
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/scamhire")

def export_feedback_to_csv():
    engine = create_engine(DATABASE_URL)
    
    with Session(engine) as session:
        # Join Feedback with scores and inputs
        statement = select(
            Feedback.actual_label, 
            EvaluationInput.payload, 
            EvaluationScore.rule_score,
            EvaluationScore.ml_score,
            EvaluationScore.rule_details, # Contains entity/company scores usually
        ).join(
            EvaluationInput, Feedback.case_id == EvaluationInput.case_id
        ).join(
            EvaluationScore, Feedback.case_id == EvaluationScore.case_id
        )
        
        results = session.exec(statement).all()
        
        text_data = []
        meta_data = []
        
        for actual_label, payload, rule_score, ml_score, rule_details in results:
            # 1. Text Data
            raw_text = payload.get("text", "")
            if raw_text:
                label_binary = 1 if actual_label == "fraud" else 0
                text_data.append({"text": raw_text, "label": label_binary})
            
            # 2. Meta Data
            # Assume rule_details contains sub-scores from the evaluator
            meta_data.append({
                "url_score": rule_details.get("url_score", 0.0),
                "text_rule_score": rule_score,
                "text_ml_score": ml_score,
                "entity_score": rule_details.get("entity_score", 0.0),
                "company_score": rule_details.get("company_score", 0.0),
                "label": 1 if actual_label == "fraud" else 0
            })
            
        # Export
        if text_data:
            df_text = pd.DataFrame(text_data)
            df_text.to_csv("data/retraining/text_training_data.csv", index=False)
            print(f"Exported {len(text_data)} text samples.")
            
        if meta_data:
            df_meta = pd.DataFrame(meta_data)
            df_meta.to_csv("data/retraining/meta_training_data.csv", index=False)
            print(f"Exported {len(meta_data)} meta samples.")

if __name__ == "__main__":
    os.makedirs("data/retraining", exist_ok=True)
    try:
        export_feedback_to_csv()
    except Exception as e:
        print(f"Export failed (DB connectivity might be missing in this env): {e}")
