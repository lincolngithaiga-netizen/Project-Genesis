import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns

# ============================================
# STEP 1: LOAD THE DATA
# ============================================

# Try to load the data (adjust filename as needed)
try:
    # Option 1: If you have the original bank dataset
    df = pd.read_csv('bank.csv')
    print("✅ Loaded bank.csv successfully!")
except FileNotFoundError:
    try:
        # Option 2: If data is in a subfolder
        df = pd.read_csv('data/bank.csv')
        print("✅ Loaded data/bank.csv successfully!")
    except FileNotFoundError:
        # Option 3: Create sample data if no file exists
        print("⚠️ Data file not found. Creating sample data for demonstration...")
        np.random.seed(42)
        n_samples = 5000
        
        df = pd.DataFrame({
            'age': np.random.randint(18, 95, n_samples),
            'job': np.random.choice(['management', 'technician', 'blue-collar', 'retired', 'services', 'admin'], n_samples),
            'marital': np.random.choice(['married', 'single', 'divorced'], n_samples),
            'education': np.random.choice(['secondary', 'tertiary', 'primary'], n_samples),
            'default': np.random.choice(['no', 'yes'], n_samples, p=[0.95, 0.05]),
            'balance': np.random.randint(-2000, 50000, n_samples),
            'housing': np.random.choice(['yes', 'no'], n_samples),
            'loan': np.random.choice(['yes', 'no'], n_samples, p=[0.15, 0.85]),
            'contact': np.random.choice(['cellular', 'telephone', 'unknown'], n_samples),
            'day': np.random.randint(1, 31, n_samples),
            'month': np.random.choice(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'], n_samples),
            'duration': np.random.randint(10, 4000, n_samples),
            'campaign': np.random.randint(1, 10, n_samples),
            'pdays': np.random.choice([-1] + list(range(1, 500)), n_samples, p=[0.6] + [0.4/499]*499),
            'previous': np.random.randint(0, 10, n_samples),
            'poutcome': np.random.choice(['unknown', 'failure', 'success'], n_samples),
            'deposit': np.random.choice(['yes', 'no'], n_samples, p=[0.3, 0.7])
        })
        print("✅ Sample data created successfully!")

print(f"Dataset shape: {df.shape}")
print(f"Columns: {df.columns.tolist()}")
print("\nFirst 5 rows:")
print(df.head())

# ============================================
# STEP 2: DATA PREPROCESSING
# ============================================

print("\n" + "="*50)
print("STEP 2: Data Preprocessing")
print("="*50)

# Check for missing values
print(f"\nMissing values:\n{df.isnull().sum()}")

# Separate features and target
X = df.drop('deposit', axis=1)
y = df['deposit']

# Convert target to binary
y = y.map({'yes': 1, 'no': 0})

print(f"\nTarget distribution:")
print(y.value_counts())
print(f"Percentage positive: {y.mean()*100:.2f}%")

# Identify categorical columns
categorical_cols = X.select_dtypes(include=['object']).columns.tolist()
numerical_cols = X.select_dtypes(include=['int64', 'float64']).columns.tolist()

print(f"\nCategorical columns: {categorical_cols}")
print(f"Numerical columns: {numerical_cols}")

# Convert categorical variables to dummy variables
X = pd.get_dummies(X, columns=categorical_cols, drop_first=True)

print(f"\nShape after one-hot encoding: {X.shape}")

# ============================================
# STEP 3: SPLIT DATA
# ============================================

print("\n" + "="*50)
print("STEP 3: Split Data into Train and Test Sets")
print("="*50)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"Training set size: {X_train.shape}")
print(f"Test set size: {X_test.shape}")
print(f"Training positive rate: {y_train.mean()*100:.2f}%")
print(f"Test positive rate: {y_test.mean()*100:.2f}%")

# ============================================
# STEP 4: TRAIN MODEL
# ============================================

print("\n" + "="*50)
print("STEP 4: Train XGBoost Model")
print("="*50)

# Create and train the model
model = xgb.XGBClassifier(
    n_estimators=300,
    learning_rate=0.05,
    max_depth=6,
    min_child_weight=1,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42,
    eval_metric='logloss',
    use_label_encoder=False
)

print("Training model...")
model.fit(
    X_train, y_train,
    eval_set=[(X_test, y_test)],
    verbose=False
)
print("✅ Model training complete!")

# ============================================
# STEP 5: MAKE PREDICTIONS AND EVALUATE
# ============================================

print("\n" + "="*50)
print("STEP 5: Model Evaluation")
print("="*50)

# Make predictions
y_pred = model.predict(X_test)
y_pred_proba = model.predict_proba(X_test)[:, 1]

# Calculate metrics
accuracy = accuracy_score(y_test, y_pred)
print(f"\nAccuracy: {accuracy:.4f}")

print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=['No Deposit', 'Yes Deposit']))

# Confusion Matrix
cm = confusion_matrix(y_test, y_pred)
print("\nConfusion Matrix:")
print(cm)

# ============================================
# STEP 6: VISUALIZATION
# ============================================

print("\n" + "="*50)
print("STEP 6: Visualizations")
print("="*50)

# Create visualizations
fig, axes = plt.subplots(2, 2, figsize=(12, 10))

# 1. Confusion Matrix Heatmap
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=axes[0, 0])
axes[0, 0].set_title('Confusion Matrix')
axes[0, 0].set_xlabel('Predicted')
axes[0, 0].set_ylabel('Actual')

# 2. Feature Importance
feature_importance = pd.DataFrame({
    'feature': X.columns,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False).head(15)

sns.barplot(data=feature_importance, x='importance', y='feature', ax=axes[0, 1])
axes[0, 1].set_title('Top 15 Feature Importances')

# 3. Prediction Distribution
axes[1, 0].hist(y_pred_proba[y_test == 0], bins=30, alpha=0.5, label='No Deposit', color='red')
axes[1, 0].hist(y_pred_proba[y_test == 1], bins=30, alpha=0.5, label='Yes Deposit', color='green')
axes[1, 0].set_title('Prediction Probability Distribution')
axes[1, 0].set_xlabel('Predicted Probability')
axes[1, 0].set_ylabel('Frequency')
axes[1, 0].legend()

# 4. ROC Curve (simplified)
from sklearn.metrics import roc_curve, auc
fpr, tpr, thresholds = roc_curve(y_test, y_pred_proba)
roc_auc = auc(fpr, tpr)

axes[1, 1].plot(fpr, tpr, label=f'ROC Curve (AUC = {roc_auc:.3f})')
axes[1, 1].plot([0, 1], [0, 1], 'k--', label='Random Classifier')
axes[1, 1].set_title('ROC Curve')
axes[1, 1].set_xlabel('False Positive Rate')
axes[1, 1].set_ylabel('True Positive Rate')
axes[1, 1].legend()

plt.tight_layout()
plt.show()

# ============================================
# STEP 7: SUMMARY
# ============================================

print("\n" + "="*50)
print("SUMMARY")
print("="*50)
print(f"✅ Model trained successfully!")
print(f"✅ Accuracy: {accuracy:.4f}")
print(f"✅ AUC Score: {roc_auc:.4f}")
print(f"✅ Test set size: {len(y_test)} samples")
print("\nTop 5 most important features:")
for i, (feature, importance) in enumerate(zip(feature_importance['feature'][:5], feature_importance['importance'][:5])):
    print(f"  {i+1}. {feature}: {importance:.4f}")

# Optional: Save the model
# model.save_model('bank_marketing_model.json')
# print("\n✅ Model saved as 'bank_marketing_model.json'")