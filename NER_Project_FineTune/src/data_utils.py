from typing import Dict, List, Tuple
from datasets import DatasetDict
from transformers import PreTrainedTokenizerBase


SPECIAL_LABEL = -100 # ignored by loss


def align_labels_with_tokens(labels: List[int], word_ids: List[int]) -> List[int]:
    """Align word-level labels to token-level labels using word_ids from fast tokenizers.
    The first token of a word gets the label, subsequent subword tokens get SPECIAL_LABEL.
    """
    previous_word_idx = None
    label_ids = []
    for word_idx in word_ids:
        if word_idx is None:
            label_ids.append(SPECIAL_LABEL)
        elif word_idx != previous_word_idx:
            label_ids.append(labels[word_idx])
        else:
            label_ids.append(SPECIAL_LABEL)
        previous_word_idx = word_idx
    return label_ids

def tokenize_and_align(ds: DatasetDict, tokenizer: PreTrainedTokenizerBase, label_all_tokens: bool = False) -> Tuple[DatasetDict, List[str]]:
    """Tokenize dataset dict with alignment and return label names list."""
    features = ds["train"].features
    label_list = features["ner_tags"].feature.names # type: ignore
    
    
    def _tokenize(batch: Dict[str, List[List[str]]]) -> Dict[str, List[List[int]]]:
        tokenized = tokenizer(
        batch["tokens"],
        truncation=True,
        is_split_into_words=True,
        return_offsets_mapping=False,
        )
    # Align labels
        aligned = []
        for i, labels in enumerate(batch["ner_tags"]):
            word_ids = tokenized.word_ids(i)
            if label_all_tokens:
                # Label all subword tokens as the same tag (IOB2 first token; inside tokens kept same tag)
                prev = None
                tmp = []
                for wid in word_ids:
                    if wid is None:
                        tmp.append(SPECIAL_LABEL)
                    elif wid != prev:
                        tmp.append(labels[wid])
                    else:
                        tmp.append(labels[wid])
                    prev = wid
                aligned.append(tmp)
            else:
                aligned.append(align_labels_with_tokens(labels, word_ids))
        tokenized["labels"] = aligned
        return tokenized
    
    tokenized_ds = ds.map(_tokenize, batched=True, remove_columns=ds["train"].column_names)
    return tokenized_ds, label_list