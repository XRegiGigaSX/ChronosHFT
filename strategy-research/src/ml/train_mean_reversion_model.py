import pandas as pd
import joblib
import os
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, precision_score

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MeanRevTrainer")

DATA_DIR = "strategy-research/data/processed"
MODEL_DIR = "strategy-research/models"
INTERVAL = "1minute"

def train():
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    # 1. Load Data
    logger.info("Loading training data...")
    train_df = pd.read_parquet(f"{DATA_DIR}/{INTERVAL}_train.parquet")
    test_df = pd.read_parquet(f"{DATA_DIR}/{INTERVAL}_test.parquet")
    
    # 2. Filter for CHOPPY Regime only
    train_chop = train_df[train_df['Target_Regime'] == 0]
    test_chop = test_df[test_df['Target_Regime'] == 0]
    
    if len(train_chop) == 0:
        logger.error("No Choppy data found!")
        return

    logger.info(f"Training on {len(train_chop)} choppy samples.")

    # 3. Prepare Features (X) and Target (y)
    target_col = "Target_Direction" # 1 = Up (Reversion Long), 0 = Not Up
    drop_cols = ["Target_Regime", "Target_Direction"]
    
    X_train = train_chop.drop(columns=drop_cols)
    y_train = train_chop[target_col]
    
    X_test = test_chop.drop(columns=drop_cols)
    y_test = test_chop[target_col]
    
    # Class Balance
    pos_ratio = y_train.sum() / len(y_train)
    logger.info(f"Class Balance (Up): {pos_ratio:.1%}")

    # 4. Train Random Forest
    clf = RandomForestClassifier(
        n_estimators=100, 
        max_depth=10, 
        class_weight='balanced',
        random_state=42, 
        n_jobs=-1
    )
    
    clf.fit(X_train, y_train)
    
    # 5. Evaluate
    y_pred = clf.predict(X_test)
    
    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred)
    baseline = 1 - (y_test.sum() / len(y_test))
    
    report = classification_report(y_test, y_pred)
    
    result_str = f"""
    Results on Choppy (Mean Rev) Test Data:
    Baseline (Lazy) Accuracy: {baseline:.4f}
    Model Accuracy: {acc:.4f}
    Precision (Hit Rate): {prec:.4f}
    Classification Report:
    {report}
    """
    
    print(result_str)
    
    with open(f"{MODEL_DIR}/mean_rev_results.txt", "w") as f:
        f.write(result_str)
        
    # 6. Save Model
    joblib.dump(clf, f"{MODEL_DIR}/mean_reversion_model.joblib")
    logger.info("Model saved.")

if __name__ == "__main__":
    train()
