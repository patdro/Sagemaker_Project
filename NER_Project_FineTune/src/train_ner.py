# src/train_ner.py
import argparse
from pathlib import Path
from typing import Dict


from datasets import load_dataset
from transformers import (
AutoTokenizer,
AutoModelForTokenClassification,
DataCollatorForTokenClassification,
TrainingArguments,
Trainer,
)


from src.data_utils import tokenize_and_align
from src.eval_utils import compute_metrics_tuple

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_name", type=str, default="bert-base-cased")
    parser.add_argument("--dataset", type=str, default="eriktks/conll2003")
    parser.add_argument("--output_dir", type=str, default="outputs/ner-model")
    parser.add_argument("--num_train_epochs", type=int, default=3)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=5e-5)
    parser.add_argument("--weight_decay", type=float, default=0.01)
    parser.add_argument("--warmup_ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    
    # 1) Load dataset (train/validation/test)
    ds = load_dataset("conll2003", trust_remote_code=True)


    
    
    # 2) Tokenizer & model
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    
    
    label_list = ds["train"].features["ner_tags"].feature.names # type: ignore
    id2label: Dict[int, str] = {i: l for i, l in enumerate(label_list)}
    label2id: Dict[str, int] = {l: i for i, l in enumerate(label_list)}
    
    
    model = AutoModelForTokenClassification.from_pretrained(
    args.model_name, num_labels=len(label_list), id2label=id2label, label2id=label2id
    )
    
    
    # 3) Preprocess with alignment
    tokenized_ds, _ = tokenize_and_align(ds, tokenizer)
    
    
    # 4) Data collator
    collator = DataCollatorForTokenClassification(tokenizer=tokenizer)
    
    
    # 5) Training args & Trainer
    training_args = TrainingArguments(
    output_dir=str(output_dir),
    evaluation_strategy="epoch",
    save_strategy="epoch",
    logging_strategy="steps",
    logging_steps=50,
    per_device_train_batch_size=args.batch_size,
    per_device_eval_batch_size=args.batch_size,
    num_train_epochs=args.num_train_epochs,
    learning_rate=args.lr,
    weight_decay=args.weight_decay,
    warmup_ratio=args.warmup_ratio,
    seed=args.seed,
    load_best_model_at_end=True,
    metric_for_best_model="f1",
    report_to="none",
    )

    def _compute_metrics(eval_pred):
        # Map ids to names for seqeval so per-entity metrics are meaningful
        from numpy import vectorize
        preds, labels = eval_pred
        # convert id matrices to name matrices while keeping -100 masked
        def map_fn(x):
            return id2label.get(int(x), "O") if int(x) != -100 else "O"
        vmap = vectorize(map_fn)
        labels_named = vmap(labels)
        preds_named = vmap(preds.argmax(-1))
        import evaluate
        m = evaluate.load("seqeval")
        res = m.compute(predictions=preds_named.tolist(), references=labels_named.tolist())
        return {
        "precision": res.get("overall_precision", 0.0),
        "recall": res.get("overall_recall", 0.0),
        "f1": res.get("overall_f1", 0.0),
        "accuracy": res.get("overall_accuracy", 0.0),
        }
    trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized_ds["train"],
    eval_dataset=tokenized_ds["validation"],
    tokenizer=tokenizer,
    data_collator=collator,
    compute_metrics=_compute_metrics,
    )
    
    
    trainer.train()
    
    
    # Evaluate on test set
    test_metrics = trainer.evaluaste(eval_dataset=tokenized_ds["test"])
    print("Test metrics:", test_metrics)
    
    
    # Save final model
    trainer.save_model(str(output_dir / "final"))
    tokenizer.save_pretrained(str(output_dir / "final"))

if __name__ == "__main__":
    main()