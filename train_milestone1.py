import os
import json
import numpy as np
import torch
from datasets import load_dataset
from transformers import (
    AutoTokenizer,
    AutoModelForTokenClassification,
    TrainingArguments,
    Trainer,
    DataCollatorForTokenClassification,
    pipeline,
)
from seqeval.metrics import classification_report, f1_score, precision_score, recall_score

def main():
    print("=" * 60)
    print("MILESTONE 1: CoNLL-2003 Fine-Tuning for Token Classification")
    print("=" * 60)

    # 1. Device check
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"PyTorch Version: {torch.__version__}")
    print(f"Using Device:    {device.upper()}")
    if device == "cuda":
        print(f"GPU Name:        {torch.cuda.get_device_name(0)}")
        print(f"GPU Memory:      {torch.cuda.get_device_properties(0).total_memory / (1024**3):.2f} GB")
    print("-" * 60)

    # 2. Load dataset
    print("Loading CoNLL-2003 dataset (via lhoestq/conll2003 mirror)...")
    dataset = load_dataset("lhoestq/conll2003")
    print(f"Dataset loaded: {len(dataset['train'])} train, {len(dataset['validation'])} val, {len(dataset['test'])} test")

    # CoNLL-2003 standard NER labels
    label_names = ["O", "B-PER", "I-PER", "B-ORG", "I-ORG", "B-LOC", "I-LOC", "B-MISC", "I-MISC"]
    print(f"Entities ({len(label_names)}): {label_names}")

    id2label = {i: label for i, label in enumerate(label_names)}
    label2id = {label: i for i, label in enumerate(label_names)}

    # 3. Load Tokenizer & Model
    model_name = "bert-base-cased"
    print(f"Loading {model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForTokenClassification.from_pretrained(
        model_name,
        num_labels=len(label_names),
        id2label=id2label,
        label2id=label2id,
    )

    # 4. Tokenize with sub-word alignment
    print("Tokenizing and aligning token labels...")
    def tokenize_and_align_labels(examples):
        tokenized = tokenizer(
            examples["tokens"],
            truncation=True,
            is_split_into_words=True,
            max_length=128,
            padding="max_length",
        )
        all_labels = []
        for i, labels in enumerate(examples["ner_tags"]):
            word_ids = tokenized.word_ids(batch_index=i)
            label_ids = []
            prev_word_id = None
            for word_id in word_ids:
                if word_id is None:
                    label_ids.append(-100)
                elif word_id != prev_word_id:
                    label_ids.append(labels[word_id])
                else:
                    label_ids.append(-100)
                prev_word_id = word_id
            all_labels.append(label_ids)
        tokenized["labels"] = all_labels
        return tokenized

    tokenized_dataset = dataset.map(
        tokenize_and_align_labels,
        batched=True,
        remove_columns=dataset["train"].column_names,
    )

    # 5. Metrics function
    def compute_metrics(eval_pred):
        preds, labels = eval_pred
        preds = np.argmax(preds, axis=2)
        true_labels = []
        pred_labels = []
        for p_row, l_row in zip(preds, labels):
            t_sent = []
            p_sent = []
            for p, l in zip(p_row, l_row):
                if l != -100:
                    t_sent.append(id2label[l])
                    p_sent.append(id2label[p])
            true_labels.append(t_sent)
            pred_labels.append(p_sent)
        return {
            "precision": precision_score(true_labels, pred_labels),
            "recall": recall_score(true_labels, pred_labels),
            "f1": f1_score(true_labels, pred_labels),
        }

    data_collator = DataCollatorForTokenClassification(tokenizer=tokenizer)

    # 6. Training config optimized for 4GB VRAM GPU
    output_dir = "./conll2003_bert_output"
    training_args = TrainingArguments(
        output_dir=output_dir,
        learning_rate=2e-5,
        per_device_train_batch_size=8,
        gradient_accumulation_steps=2,
        per_device_eval_batch_size=16,
        num_train_epochs=3,
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        logging_steps=100,
        report_to="none",
        fp16=(device == "cuda"),
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_dataset["train"],
        eval_dataset=tokenized_dataset["validation"],
        tokenizer=tokenizer,
        data_collator=data_collator,
        compute_metrics=compute_metrics,
    )

    print("-" * 60)
    print("Starting training (3 epochs)...")
    trainer.train()
    print("Training finished!")
    print("-" * 60)

    # 7. Evaluate on Test set
    print("Evaluating on the official CoNLL-2003 TEST set...")
    test_results = trainer.evaluate(tokenized_dataset["test"])
    
    prec = test_results["eval_precision"]
    rec = test_results["eval_recall"]
    f1 = test_results["eval_f1"]

    print("\n" + "=" * 60)
    print(f"OFFICIAL TEST SET RESULTS:")
    print(f"  Precision: {prec * 100:.2f}%")
    print(f"  Recall:    {rec * 100:.2f}%")
    print(f"  F1 Score:  {f1 * 100:.2f}%")
    print("=" * 60)

    # Save metrics
    metrics_summary = {
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "passed": bool(f1 >= 0.88),
    }
    with open("milestone1_metrics.json", "w") as f:
        json.dump(metrics_summary, f, indent=2)

    # 8. Per-entity breakdown
    preds_out = trainer.predict(tokenized_dataset["test"])
    preds = np.argmax(preds_out.predictions, axis=2)
    labels = preds_out.label_ids

    true_labels = []
    pred_labels = []
    for p_row, l_row in zip(preds, labels):
        t_sent = []
        p_sent = []
        for p, l in zip(p_row, l_row):
            if l != -100:
                t_sent.append(id2label[l])
                p_sent.append(id2label[p])
        true_labels.append(t_sent)
        pred_labels.append(p_sent)

    report_str = classification_report(true_labels, pred_labels)
    print("\nPer-Entity Classification Report:\n" + report_str)
    with open("classification_report.txt", "w") as f:
        f.write(report_str)

    # 9. Test inference pipeline
    print("-" * 60)
    print("Testing Live Model Inference:")
    ner_pipe = pipeline("ner", model=model, tokenizer=tokenizer, aggregation_strategy="simple", device=(0 if device == "cuda" else -1))
    sample_texts = [
        "Narendra Modi met with Angela Merkel in Berlin.",
        "Tata Consultancy Services launched a new digital lab in Hyderabad.",
        "Sundar Pichai announced new Gemini models from Google headquarters in California.",
    ]
    for text in sample_texts:
        print(f"\nText: \"{text}\"")
        for ent in ner_pipe(text):
            print(f"   [Found: {ent['word']}] -> {ent['entity_group']} ({ent['score']:.2f})")

    print("\n" + "=" * 60)
    if f1 >= 0.88:
        print(f"SUCCESS: Milestone 1 Achieved with F1 score of {f1*100:.2f}%! (Target >= 88.0%)")
    else:
        print(f"Note: F1 reached {f1*100:.2f}%.")
    print("=" * 60)

if __name__ == "__main__":
    main()
