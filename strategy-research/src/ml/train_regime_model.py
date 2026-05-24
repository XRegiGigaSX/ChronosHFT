import pandas as pd
import joblib
import os
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("RegimeTrainer")

DATA_DIR = "strategy-research/data/processed"
MODEL_DIR = "strategy-research/models"
INTERVAL = "1minute" # We use 1-minute data for the switch

def train():
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    # 1. Load Data
    logger.info("Loading training data...")
    train_path = f"{DATA_DIR}/{INTERVAL}_train.parquet"
    test_path = f"{DATA_DIR}/{INTERVAL}_test.parquet"
    
    if not os.path.exists(train_path):
        logger.error(f"Training data not found at {train_path}")
        return

    train_df = pd.read_parquet(train_path)
    test_df = pd.read_parquet(test_path)
    
    # Separate Features (X) and Target (y)
    # The processed file contains both. We need to separate `Target_Regime`
    
    target_col = "Target_Regime"
    drop_cols = ["Target_Regime", "Target_Direction"] 
    # Note: Prepare script kept 'Target_Regime' and 'Target_Direction' columns
    
    X_train = train_df.drop(columns=drop_cols)
    y_train = train_df[target_col]
    
    X_test = test_df.drop(columns=drop_cols)
    y_test = test_df[target_col]
    
    logger.info(f"Training on {len(X_train)} samples. Features: {X_train.shape[1]}")
    
    # 2. Train Model
    # Random Forest is robust and handles non-linearities well for regime detection
    clf = RandomForestClassifier(
        n_estimators=100, 
        max_depth=10, 
        random_state=42, 
        n_jobs=-1,
        class_weight='balanced' # Handle potential imbalance between Trend/Chop
    )
    
    clf.fit(X_train, y_train)
    
    # 3. Evaluate
    y_pred = clf.predict(X_test)
    
    acc = accuracy_score(y_test, y_pred)
    logger.info(f"Test Accuracy: {acc:.4f}")
    logger.info("\n" + classification_report(y_test, y_pred))
    
    # 4. Save Model
    model_path = f"{MODEL_DIR}/regime_model.joblib"
    joblib.dump(clf, model_path)
    logger.info(f"Model saved to {model_path}")

if __name__ == "__main__":
    train()
