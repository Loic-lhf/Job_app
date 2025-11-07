# TODO : pas assez de données pour ce script en fait...

#%%## Importations #####
import re

import pandas as pd
import numpy as np

import tkinter as tk
from tkinter import messagebox, filedialog

from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score

import matplotlib.pyplot as plt
import seaborn as sns


#%%## Parameters #####
mode = "training" # ["annotation", "training", "prediction"]

#%%## Functions #####
def clean_multilingual_text(t):
    t = t.lower()
    t = re.sub(r"[^\w\s]", " ", t)
    mots = [mot for mot in t.split() if mot not in stop_all]
    return " ".join(mots)

def df_preparation(df):
        df.fillna("none", inplace=True)
        df["Text"] = df["Title"] + " - " + df["Company"] + " (" + df["Location"] + ")"
        # TODO : maybe some text pretreatment here
        df["Text"] = df["Text"].str.lower()

        return df

def label_texts_gui(df: pd.DataFrame, text_col: str = "Text", label_col: str = "label") -> pd.DataFrame:
    """
    Aesthetic GUI for labeling texts in a DataFrame as positive (1) or negative (0).
    Works with any DataFrame index type. Adds 'label' column to a copy.
    """
    if text_col not in df.columns:
        raise ValueError(f"DataFrame must contain a '{text_col}' column")

    df = df.copy()
    if label_col not in df.columns:
        df[label_col] = None

    index_list = list(df.index)
    total = len(index_list)
    pos = {"i": 0}

    # --- GUI Setup ---
    root = tk.Tk()
    root.title("Text Labeling Tool")
    root.geometry("700x500")
    root.configure(bg="#f4f6f9")

    # --- Title ---
    title = tk.Label(
        root,
        text="Text Labeling Interface",
        font=("Helvetica", 20, "bold"),
        bg="#f4f6f9",
        fg="#333",
    )
    title.pack(pady=(15, 5))

    # --- Text Display ---
    text_frame = tk.Frame(root, bg="#f4f6f9")
    text_frame.pack(fill="both", expand=True, padx=20, pady=(10, 0))

    text_widget = tk.Text(
        text_frame,
        wrap="word",
        height=10,
        padx=20,
        pady=20,
        font=("Helvetica", 13),
        bg="white",
        fg="#222",
        relief="flat",
        bd=3,
    )
    text_widget.pack(side="left", fill="both", expand=True)
    text_widget.configure(state="disabled")

    scrollbar = tk.Scrollbar(text_frame, command=text_widget.yview)
    scrollbar.pack(side="right", fill="y")
    text_widget.config(yscrollcommand=scrollbar.set)

    # --- Progress + Index ---
    progress_var = tk.StringVar()
    progress_label = tk.Label(
        root, textvariable=progress_var, font=("Helvetica", 12), bg="#f4f6f9", fg="#555"
    )
    progress_label.pack(pady=(8, 2))

    id_var = tk.StringVar()
    id_label = tk.Label(
        root, textvariable=id_var, font=("Helvetica", 10, "italic"), bg="#f4f6f9", fg="#777"
    )
    id_label.pack()

    # --- Button Styles ---
    def styled_button(parent, text, color, command, w=15, h=2):
        return tk.Button(
            parent,
            text=text,
            command=command,
            width=w,
            height=h,
            bg=color,
            fg="white",
            relief="flat",
            font=("Helvetica", 12, "bold"),
            activebackground="#333",
            cursor="hand2",
            bd=0,
        )

    # --- Button Frame (uses grid only here) ---
    btn_frame = tk.Frame(root, bg="#f4f6f9")
    btn_frame.pack(pady=15)

    pos_btn = styled_button(btn_frame, "Positive", "#4CAF50", lambda: set_label(1))
    pos_btn.grid(row=0, column=0, padx=15, pady=5)

    neg_btn = styled_button(btn_frame, "Negative", "#E74C3C", lambda: set_label(0))
    neg_btn.grid(row=0, column=1, padx=15, pady=5)

    back_btn = styled_button(btn_frame, "Back", "#7A7A7A", lambda: go_back(), w=10, h=1)
    back_btn.grid(row=1, column=0, padx=10, pady=8)

    quit_btn = styled_button(btn_frame, "Quit", "#FF7B00", lambda: on_close(), w=12, h=1)
    quit_btn.grid(row=1, column=1, padx=10, pady=5)

    # --- Functions ---
    def show_current():
        i = pos["i"]
        if i >= total:
            progress_var.set(f"Finished: labeled {total}/{total}.")
            id_var.set("")
            text_widget.configure(state="normal")
            text_widget.delete("1.0", tk.END)
            text_widget.insert(tk.END, "🎉 All texts labeled. You can now save and quit.")
            text_widget.configure(state="disabled")
            return

        idx = index_list[i]
        text_entry = df.at[idx, text_col]
        display_text = "" if pd.isna(text_entry) else str(text_entry)

        text_widget.configure(state="normal")
        text_widget.delete("1.0", tk.END)
        text_widget.insert(tk.END, display_text)
        text_widget.configure(state="disabled")

        progress_var.set(f"Item {i+1}/{total}")
        id_var.set(f"Index: {repr(idx)}")

    def set_label(value: int):
        i = pos["i"]
        if i >= total:
            return
        idx = index_list[i]
        df.at[idx, label_col] = int(value)
        pos["i"] += 1
        show_current()

    def go_back():
        if pos["i"] > 0:
            pos["i"] -= 1
            show_current()

    def save_csv():
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Save labeled DataFrame as..."
        )
        if not file_path:
            return
        df.to_csv(file_path, index=True)
        messagebox.showinfo("Saved", f"✅ Saved to {file_path}")

    def on_close():
        if messagebox.askyesno("Quit", "Do you want to save the labeled DataFrame before quitting?"):
            save_csv()
        root.destroy()

    # --- Keyboard shortcuts ---
    root.protocol("WM_DELETE_WINDOW", on_close)

    # --- Start ---
    show_current()
    root.mainloop()

    return df

def tfidf_approach(df):
    """
    TF-IDF classification and classiques ML models
    """
    print("=" * 60)
    print("OPTION 1 : TF-IDF + Classic models")
    print("=" * 60)
    
    # Préparation des données
    X = df['Text']
    y = df['label']
    
    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"\nDistribution des classes:")
    print(f"Train - Classe 0: {sum(y_train == 0)}, Classe 1: {sum(y_train == 1)}")
    print(f"Test  - Classe 0: {sum(y_test == 0)}, Classe 1: {sum(y_test == 1)}")
    
    # Vectorisation TF-IDF
    # max_features limité pour éviter l'overfitting sur petit dataset
    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),  # unigrammes et bigrammes
        min_df=2,  # ignore les termes trop rares
        max_df=0.9,  # ignore les termes trop fréquents
        strip_accents='unicode'
    )
    
    X_train_tfidf = vectorizer.fit_transform(X_train)
    X_test_tfidf = vectorizer.transform(X_test)
    
    print(f"\nTF-IDF features: {X_train_tfidf.shape[1]}")
    
    # Modèle 1 : Logistic Regression
    print("\n--- Logistic Regression ---")
    lr_model = LogisticRegression(
        max_iter=1000,
        class_weight='balanced',  # gère le déséquilibre des classes
        random_state=42
    )
    lr_model.fit(X_train_tfidf, y_train)
    
    # Prédictions
    y_pred_lr = lr_model.predict(X_test_tfidf)
    y_proba_lr = lr_model.predict_proba(X_test_tfidf)[:, 1]
    
    print("\nTest results:")
    print(classification_report(y_test, y_pred_lr, target_names=['Not interesting', 'Interesting']))
    print(f"ROC AUC Score: {roc_auc_score(y_test, y_proba_lr):.4f}")
    
    # Cross-validation
    cv_scores = cross_val_score(
        lr_model, X_train_tfidf, y_train, 
        cv=StratifiedKFold(n_splits=5), 
        scoring='f1'
    )
    print(f"\nCross-validation F1-score: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
    
    # Mots les plus importants (Logistic Regression)
    print("\n--- Top-15 words for 'positive' assessment ---")
    feature_names = vectorizer.get_feature_names_out()
    coef = lr_model.coef_[0]
    top_indices = np.argsort(coef)[-15:][::-1]
    for idx in top_indices:
        print(f"{feature_names[idx]}: {coef[idx]:.4f}")


    # Modèle 2 : Random Forest
    print("\n--- Random Forest ---")
    rf_model = RandomForestClassifier(
        n_estimators=200,
        max_depth=20,
        class_weight='balanced',
        random_state=42,
        n_jobs=-1
    )
    rf_model.fit(X_train_tfidf, y_train)
    
    y_pred_rf = rf_model.predict(X_test_tfidf)
    y_proba_rf = rf_model.predict_proba(X_test_tfidf)[:, 1]
    
    print("\nTest results:")
    print(classification_report(y_test, y_pred_rf, target_names=['Not interesting', 'interesting']))
    print(f"ROC AUC Score: {roc_auc_score(y_test, y_proba_rf):.4f}")
    
    # Cross-validation
    cv_scores = cross_val_score(
        rf_model, X_train_tfidf, y_train, 
        cv=StratifiedKFold(n_splits=5), 
        scoring='f1'
    )
    print(f"\nCross-validation F1-score: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
  
    return lr_model, rf_model, vectorizer

def transformers_approach(df):
    """
    Classification avec DistilBERT multilingue
    Nécessite: pip install transformers torch scikit-learn
    """
    print("\n" + "=" * 60)
    print("OPTION 2 : DistilBERT multilingual")
    print("=" * 60)
    
    try:
        from transformers import (
            AutoTokenizer, 
            AutoModelForSequenceClassification,
            Trainer, 
            TrainingArguments
        )
        import torch
        from torch.utils.data import Dataset
    except ImportError:
        print("\nMissing packages. Install with:")
        print("pip install transformers torch")
        return None
    
    # Préparation des données
    X = df['Text'].values
    y = df['label'].values
    
    # Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Modèle multilingue léger
    model_name = "distilbert-base-multilingual-cased"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    
    print(f"\nLoaded model: {model_name}")
    print(f"Train samples: {len(X_train)}, Test samples: {len(X_test)}")
    
    # Dataset personnalisé
    class JobDataset(Dataset):
        def __init__(self, texts, labels, tokenizer, max_length=256):
            self.texts = texts
            self.labels = labels
            self.tokenizer = tokenizer
            self.max_length = max_length
        
        def __len__(self):
            return len(self.texts)
        
        def __getitem__(self, idx):
            text = str(self.texts[idx])
            label = self.labels[idx]
            
            encoding = self.tokenizer(
                text,
                add_special_tokens=True,
                max_length=self.max_length,
                padding='max_length',
                truncation=True,
                return_tensors='pt'
            )
            
            return {
                'input_ids': encoding['input_ids'].flatten(),
                'attention_mask': encoding['attention_mask'].flatten(),
                'labels': torch.tensor(label, dtype=torch.long)
            }
    
    # Création des datasets
    train_dataset = JobDataset(X_train, y_train, tokenizer)
    test_dataset = JobDataset(X_test, y_test, tokenizer)
    
    # Modèle
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels=2
    )
    
    # Configuration d'entraînement
    training_args = TrainingArguments(
        output_dir='./results',
        num_train_epochs=3,  # Peut être augmenté à 4-5
        per_device_train_batch_size=8,
        per_device_eval_batch_size=16,
        warmup_steps=100,
        weight_decay=0.01,
        logging_dir='./logs',
        logging_steps=50,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        learning_rate=2e-5,
    )
    
    # Métriques
    def compute_metrics(eval_pred):
        from sklearn.metrics import accuracy_score, precision_recall_fscore_support
        predictions, labels = eval_pred
        predictions = np.argmax(predictions, axis=1)
        
        accuracy = accuracy_score(labels, predictions)
        precision, recall, f1, _ = precision_recall_fscore_support(
            labels, predictions, average='binary'
        )
        
        return {
            'accuracy': accuracy,
            'f1': f1,
            'precision': precision,
            'recall': recall
        }
    
    # Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=test_dataset,
        compute_metrics=compute_metrics
    )
    
    # Entraînement
    print("\nTraining...")
    trainer.train()
    
    # Évaluation
    print("\nTest evaluation:")
    results = trainer.evaluate()
    for key, value in results.items():
        print(f"{key}: {value:.4f}")
    
    # Prédictions détaillées
    predictions = trainer.predict(test_dataset)
    y_pred = np.argmax(predictions.predictions, axis=1)
    
    print("\n" + classification_report(
        y_test, y_pred, 
        target_names=['Not interesting', 'Interesting']
    ))
    
    return model, tokenizer, trainer


#%%## Main #####
if __name__ == "__main__":
    if mode=="annotation":
        df_offers = pd.read_csv(
              "training_batch.csv", index_col=0,
              parse_dates=["Publication", "Expiration"])
        df_offers = df_preparation(df_offers)

        labeled_df = label_texts_gui(df_offers)
    
    elif mode=="training":
        df_training = pd.read_csv("training_batch.csv", index_col=0)

        res_tfid = tfidf_approach(df_training)
        # res_tran = transformers_approach(df_training)
