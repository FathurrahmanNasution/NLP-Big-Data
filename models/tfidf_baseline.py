import argparse
import mlflow
import numpy as np
from datasets import load_dataset
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.preprocessing import LabelEncoder

def train_baseline(evaluate_only=False):
    print("Loading clinc_oos dataset...")
    # Using 'plus' which includes out-of-scope queries
    dataset = load_dataset("clinc_oos", "plus")
    
    # Get intent names for human-readable output
    intent_names = dataset["train"].features["intent"].names
    
    # Train, validation, test splits are already provided
    train_data = dataset["train"]
    val_data = dataset["validation"]
    test_data = dataset["test"]
    
    X_train = train_data["text"]
    y_train = train_data["intent"]
    
    X_val = val_data["text"]
    y_val = val_data["intent"]
    
    X_test = test_data["text"]
    y_test = test_data["intent"]
    
    print(f"Train size: {len(X_train)}, Val size: {len(X_val)}, Test size: {len(X_test)}")
    print(f"Number of intents: {len(intent_names)}")
    
    # Define the pipeline: TF-IDF -> LinearSVC
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), max_features=10000)),
        ('clf', LinearSVC(random_state=42, dual='auto'))
    ])
    
    mlflow.set_experiment("Intent_Classification_Baseline")
    
    with mlflow.start_run(run_name="TFIDF_LinearSVC"):
        print("Training TF-IDF + LinearSVC baseline...")
        pipeline.fit(X_train, y_train)
        
        print("Evaluating on test set...")
        predictions = pipeline.predict(X_test)
        
        acc = accuracy_score(y_test, predictions)
        f1_weighted = f1_score(y_test, predictions, average='weighted')
        
        print(f"Test Accuracy: {acc:.4f}")
        print(f"Test Weighted F1: {f1_weighted:.4f}")
        
        # Log to MLflow
        mlflow.log_param("model_type", "LinearSVC")
        mlflow.log_param("max_features", 10000)
        mlflow.log_param("ngram_range", "(1, 2)")
        
        mlflow.log_metric("test_accuracy", acc)
        mlflow.log_metric("test_f1_weighted", f1_weighted)
        
        # We can also log the model itself
        mlflow.sklearn.log_model(pipeline, "tfidf_svm_model")
        
        if evaluate_only:
            # Show detailed report with human-readable intent names
            print("\nClassification Report (Top/Bottom intents by F1):")
            report = classification_report(y_test, predictions, output_dict=True)
            # Map integer label keys to intent names
            f1_scores = {}
            for k, v in report.items():
                if isinstance(v, dict) and 'f1-score' in v:
                    try:
                        label_name = intent_names[int(k)]
                    except (ValueError, IndexError):
                        label_name = str(k)
                    f1_scores[label_name] = v['f1-score']
            sorted_classes = sorted(f1_scores.items(), key=lambda x: x[1], reverse=True)
            print("Top 5 Intents by F1:")
            for cls, score in sorted_classes[:5]:
                print(f"  {cls}: {score:.4f}")
            print("Bottom 5 Intents by F1:")
            for cls, score in sorted_classes[-5:]:
                print(f"  {cls}: {score:.4f}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluate", action="store_true", help="Evaluate the model and print detailed metrics")
    args = parser.parse_args()
    
    train_baseline(evaluate_only=args.evaluate)
