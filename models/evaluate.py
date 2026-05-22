import argparse
import mlflow
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from datasets import load_dataset
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
import torch

def generate_confusion_matrix_plot(y_true, y_pred, labels, filename):
    """
    Generates and saves a confusion matrix heatmap.
    For 150 intents, this is very large, so we might want to group them or show top N.
    We'll show top 20 most confused pairs instead of a full 150x150 matrix.
    """
    cm = confusion_matrix(y_true, y_pred)
    
    # Let's just create a dataframe for the errors
    errors = []
    for i in range(len(labels)):
        for j in range(len(labels)):
            if i != j and cm[i, j] > 0:
                errors.append({
                    'True Label': labels[i],
                    'Predicted': labels[j],
                    'Count': cm[i, j]
                })
    
    err_df = pd.DataFrame(errors)
    if not err_df.empty:
        err_df = err_df.sort_values(by='Count', ascending=False).head(20)
        
        plt.figure(figsize=(10, 8))
        sns.barplot(data=err_df, x='Count', y='True Label', hue='Predicted', dodge=False)
        plt.title('Top 20 Misclassifications')
        plt.tight_layout()
        plt.savefig(filename)
        plt.close()

def evaluate_models():
    """
    This script is intended to run both models (if available) and generate a comparison report.
    For simplicity, it just loads the dataset and outlines the evaluation framework.
    """
    print("Loading test dataset for evaluation...")
    dataset = load_dataset("clinc_oos", "plus")
    test_data = dataset["test"]
    
    intents = test_data.features["intent"].names
    
    print(f"Total test samples: {len(test_data)}")
    print(f"Total classes: {len(intents)}")
    
    print("\nTo evaluate TF-IDF Baseline, run:")
    print("python models/tfidf_baseline.py --evaluate")
    
    print("\nTo evaluate DistilBERT, run:")
    print("python models/distilbert_classifier.py --evaluate")
    
    print("\nCheck MLflow UI (http://localhost:5000) for comparative metrics.")
    print("The models will log their respective 'test_accuracy' and 'test_f1_weighted' to MLflow.")

if __name__ == "__main__":
    evaluate_models()
