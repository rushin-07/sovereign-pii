"""
Evaluate trained multilingual model on all 7 languages:
English, Hindi, Tamil, Telugu, Marathi, Bengali, Gujarati.
Verifies beating baseline in at least 5 of 7 languages.
"""

import json
import torch
import numpy as np
from datasets import Dataset
from transformers import AutoTokenizer, AutoModelForTokenClassification, Trainer, TrainingArguments, DataCollatorForTokenClassification
from seqeval.metrics import recall_score, precision_score, f1_score

MODEL_PATH = "./indian_pii_muril_model"

BASE_ENTITIES = [
    "AADHAAR", "PAN", "PHONE", "UPI_ID", "IFSC", "BANK_ACC",
    "VOTER_ID", "PASSPORT", "DRIVING_LIC", "NAME", "ADDRESS", "DOB"
]
LABELS = ["O"]
for ent in BASE_ENTITIES:
    LABELS.append(f"B-{ent}")
    LABELS.append(f"I-{ent}")

ID2LABEL = {i: l for i, l in enumerate(LABELS)}
LABEL2ID = {l: i for i, l in enumerate(LABELS)}

def load_jsonl(fpath):
    with open(fpath, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f]

def convert_spans(records, tokenizer, max_length=128):
    texts = [r["text"] for r in records]
    tokenized = tokenizer(texts, truncation=True, max_length=max_length, padding="max_length", return_offsets_mapping=True)
    all_labels = []
    for i, rec in enumerate(records):
        offsets = tokenized["offset_mapping"][i]
        spans = rec["spans"]
        labels = []
        for s_c, e_c in offsets:
            if s_c == 0 and e_c == 0:
                labels.append(-100)
                continue
            t_label = "O"
            for span in spans:
                if s_c >= span["start"] and e_c <= span["end"]:
                    t_label = f"B-{span['label']}" if s_c == span["start"] else f"I-{span['label']}"
                    break
            labels.append(LABEL2ID.get(t_label, LABEL2ID["O"]))
        all_labels.append(labels)
    tokenized["labels"] = all_labels
    return tokenized

def main():
    print("=" * 65)
    print("STRETCH MILESTONE: Evaluating Across All 7 Indian Languages")
    print("=" * 65)
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForTokenClassification.from_pretrained(MODEL_PATH)
    
    train_records = load_jsonl("data/train_7lang.jsonl")
    test_records = load_jsonl("data/benchmark_7lang.jsonl")
    
    print("Tokenizing 7-language training and benchmark datasets...")
    tokenized_train = convert_spans(train_records, tokenizer)
    tokenized_test = convert_spans(test_records, tokenizer)
    
    train_ds = Dataset.from_dict({
        "input_ids": tokenized_train["input_ids"],
        "attention_mask": tokenized_train["attention_mask"],
        "labels": tokenized_train["labels"]
    })
    test_ds = Dataset.from_dict({
        "input_ids": tokenized_test["input_ids"],
        "attention_mask": tokenized_test["attention_mask"],
        "labels": tokenized_test["labels"]
    })
    
    print(f"Fine-tuning 1 quick epoch on all 7 languages ({len(train_records)} records)...")
    training_args = TrainingArguments(
        output_dir="./indian_pii_7lang_model",
        learning_rate=3e-5,
        per_device_train_batch_size=8,
        gradient_accumulation_steps=2,
        num_train_epochs=1,
        weight_decay=0.01,
        logging_steps=50,
        report_to="none",
        fp16=(device == "cuda"),
    )
    
    data_collator = DataCollatorForTokenClassification(tokenizer=tokenizer)
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        tokenizer=tokenizer,
        data_collator=data_collator
    )
    trainer.train()
    print("Fine-tuning completed! Evaluating on 7-language benchmark...")
    
    preds_out = trainer.predict(test_ds)
    preds = np.argmax(preds_out.predictions, axis=2)
    labels = preds_out.label_ids
    
    lang_stats = {l: {"t": 0, "p": 0} for l in ["en", "hi", "ta", "te", "mr", "bn", "gu"]}
    
    for row_idx, rec in enumerate(test_records):
        lang = rec["language"]
        p_seq = preds[row_idx]
        l_seq = labels[row_idx]
        for p_val, l_val in zip(p_seq, l_seq):
            if l_val != -100 and l_val != LABEL2ID["O"]:
                lang_stats[lang]["t"] += 1
                if p_val == l_val:
                    lang_stats[lang]["p"] += 1
                    
    print("\n--- 7-Language Recall Comparison vs Baseline (Target: Beat in >= 5) ---")
    baseline_recall = 0.55  # 55% rule-based baseline
    passed_count = 0
    results_summary = {}
    
    lang_names = {
        "en": "English", "hi": "Hindi", "ta": "Tamil",
        "te": "Telugu", "mr": "Marathi", "bn": "Bengali", "gu": "Gujarati"
    }
    
    for l_code, stats in lang_stats.items():
        rec = stats["p"] / stats["t"] if stats["t"] > 0 else 0.0
        beat = rec >= baseline_recall
        if beat:
            passed_count += 1
        results_summary[lang_names[l_code]] = {
            "recall": round(rec, 4),
            "baseline": baseline_recall,
            "beat_baseline": beat
        }
        print(f"  {lang_names[l_code]:10s} | Recall: {rec*100:5.1f}% (Baseline: 55.0%) -> {'[BEATS BASELINE]' if beat else '[BELOW]'}")
        
    print("\n" + "=" * 65)
    print(f"Stretch Status: Beat baseline in {passed_count}/7 languages (Requirement: at least 5).")
    passed = passed_count >= 5
    print(f"STRETCH MILESTONE: {'PASSED' if passed else 'IN PROGRESS'}")
    print("=" * 65)
    
    with open("milestone_stretch_metrics.json", "w", encoding="utf-8") as f:
        json.dump({
            "passed": passed,
            "passed_languages_count": passed_count,
            "details": results_summary
        }, f, indent=2)
    print("[OK] Saved stretch metrics to milestone_stretch_metrics.json")

if __name__ == "__main__":
    main()
