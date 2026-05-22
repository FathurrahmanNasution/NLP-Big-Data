import argparse
import os
import torch
import numpy as np
import mlflow
from datasets import load_dataset
from sklearn.metrics import accuracy_score, f1_score
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer,
    DataCollatorWithPadding
)

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=-1)
    
    acc = accuracy_score(labels, predictions)
    f1 = f1_score(labels, predictions, average="weighted")
    
    return {"accuracy": acc, "f1": f1}

def train_distilbert(evaluate_only=False):
    print("Loading CLINC150 dataset...")
    dataset = load_dataset("clinc_oos", "plus")
    
    # Get number of labels and their names
    intents = dataset["train"].features["intent"].names
    num_labels = len(intents)
    
    id2label = {i: label for i, label in enumerate(intents)}
    label2id = {label: i for i, label in enumerate(intents)}
    
    model_name = "distilbert-base-uncased"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    
    def tokenize_function(examples):
        return tokenizer(examples["text"], padding=False, truncation=True, max_length=128)
    
    print("Tokenizing dataset...")
    tokenized_datasets = dataset.map(tokenize_function, batched=True)
    
    # Rename 'intent' column to 'labels' — required by HuggingFace Trainer
    tokenized_datasets = tokenized_datasets.rename_column("intent", "labels")
    
    data_collator = DataCollatorWithPadding(tokenizer=tokenizer)
    
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=num_labels,
        id2label=id2label,
        label2id=label2id
    )
    
    output_dir = "./saved_models/distilbert-intent"
    
    training_args = TrainingArguments(
        output_dir=output_dir,
        learning_rate=2e-5,
        per_device_train_batch_size=16,
        per_device_eval_batch_size=16,
        gradient_accumulation_steps=2,
        num_train_epochs=3,
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        fp16=torch.cuda.is_available(), # Use mixed precision if on GPU (RTX 5060)
        report_to="mlflow",             # Log to MLflow
        push_to_hub=False,
    )
    
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_datasets["train"],
        eval_dataset=tokenized_datasets["validation"],
        processing_class=tokenizer,
        data_collator=data_collator,
        compute_metrics=compute_metrics,
    )
    
    # We set MLflow experiment manually so we can group it
    mlflow.set_experiment("Intent_Classification_DistilBERT")
    
    if not evaluate_only:
        print("Starting DistilBERT fine-tuning...")
        trainer.train()
        print("Training complete. Saving best model...")
        trainer.save_model(output_dir)
        print(f"Model saved to {output_dir}")
        
    print("Evaluating on test set...")
    test_results = trainer.evaluate(tokenized_datasets["test"], metric_key_prefix="test")
    print(f"Test Accuracy: {test_results['test_accuracy']:.4f}")
    print(f"Test F1: {test_results['test_f1']:.4f}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluate", action="store_true", help="Only evaluate (requires pre-trained model)")
    args = parser.parse_args()
    
    # If evaluating only, we still use the trainer logic but skip trainer.train()
    # It assumes the model was saved to ./saved_models/distilbert-intent
    train_distilbert(evaluate_only=args.evaluate)
