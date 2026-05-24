import pandas as pd
import joblib
import os
import logging
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, accuracy_score, precision_score

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("TrendTrainer")

DATA_DIR = "strategy-research/data/processed"
MODEL_DIR = "strategy-research/models"
INTERVAL = "1minute"

def train():
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    # 1. Load Data
    logger.info("Loading training data...")
    train_df = pd.read_parquet(f"{DATA_DIR}/{INTERVAL}_train.parquet")
    test_df = pd.read_parquet(f"{DATA_DIR}/{INTERVAL}_test.parquet")
    
    # 2. Filter for TRENDING Regime only
    # The Trend Model should only be trained on data where the Regime Classifier says "Trend" (Target_Regime=1)
    # This specializes the model.
    # Note: In production, we use the predicted regime. Here we use the label or could use predicted.
    # Using label is "Oracle" training - learning the ideal behavior in ideal conditions.
    
    train_trend = train_df[train_df['Target_Regime'] == 1]
    test_trend = test_df[test_df['Target_Regime'] == 1]
    
    if len(train_trend) == 0:
        logger.error("No trending data found! Check Target_Regime generation.")
        return

    logger.info(f"Training on {len(train_trend)} trending samples (out of {len(train_df)} total).")

    # 3. Prepare Features (X) and Target (y)
    target_col = "Target_Direction" # 1 = Up, 0 = Not Up
    drop_cols = ["Target_Regime", "Target_Direction"]
    
    X_train = train_trend.drop(columns=drop_cols)
    y_train = train_trend[target_col]
    
    X_test = test_trend.drop(columns=drop_cols)
    y_test = test_trend[target_col]
    
    # Check Class Balance
    pos_ratio = y_train.sum() / len(y_train)
    logger.info(f"Class Balance (Up): {pos_ratio:.1%}")

    # 4. Train XGBoost
    # Using scale_pos_weight to handle class imbalance if any
    scale_weight = (len(y_train) - y_train.sum()) / y_train.sum()
    
    model = XGBClassifier(
        n_estimators=100,
        max_depth=5,
        learning_rate=0.1,
        scale_pos_weight=scale_weight,
        eval_metric='logloss',
        random_state=42,
        n_jobs=-1
    )
    
    model.fit(X_train, y_train)
    
    # 5. Evaluate
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    
    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred)
    baseline = 1 - (y_test.sum() / len(y_test))
    
    logger.info(f"Results on Trending Test Data:")
    logger.info(f"Baseline (Lazy) Accuracy: {baseline:.4f}")
    logger.info(f"Model Accuracy: {acc:.4f}")
    logger.info(f"Precision (Hit Rate): {prec:.4f}")
    
    report = classification_report(y_test, y_pred)
    result_str = f"""
    Results on Trending Test Data:
    Baseline (Lazy) Accuracy: {baseline:.4f}
    Model Accuracy: {acc:.4f}
    Precision (Hit Rate): {prec:.4f}
    Classification Report:
    {report}
    """
    
    print(result_str)
    
    with open("strategy-research/models/trend_model_results.txt", "w") as f:
        f.write(result_str)
        
    logger.info("Results saved to trend_model_results.txt")
    
    # 6. Save Model
    model_path = f"{MODEL_DIR}/trend_model.json"
    model.save_model(model_path)
    logger.info(f"Model saved to {model_path}")

if __name__ == "__main__":
    train()
