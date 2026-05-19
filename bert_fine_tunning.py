import pandas as pd
import torch
from datasets import Dataset, DatasetDict
from transformers import AutoTokenizer, AutoModelForSequenceClassification , Trainer, TrainingArguments, AutoConfig
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, ConfusionMatrixDisplay
import matplotlib.pyplot as plt
import os 

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
if not torch.cuda.is_bf16_supported():
    print("Device and cuda don't support Bfloat16, do something")

def stratified_train_val_split(df, target_column):
    train, val = train_test_split(
        df,
        test_size=0.2,
        stratify=df[target_column],
        random_state=42
    )
    return train, val

def compute_metrics(pred):
    labels = pred.label_ids
    preds = pred.predictions.argmax(-1)
    # print(preds)
    f1_mi = f1_score(labels, preds, average='micro')
    f1_ma = f1_score(labels, preds, average='macro')
    acc = accuracy_score(labels, preds)
    return {
        'accuracy': acc,
        'f1-macro': f1_ma,
        'f1-micro': f1_mi
    }

"""
Download the dataset 
"""
def encode(x): 
    C = {"odio": 0, "neutro": 1, "positivo": 2} 
    return C[x]


def decode(x): 
    C = { 0 : "odio", 1 : "neutro", 2 : "positivo"} 
    return C[x]

def labels(x):
    return ["odio", "neutro", "positivo"]

# dataset = load_dataset("Veronyka/base-dados-odio-lgbtqia", data_files= "base-instagram-separada-odio-lgbt-anotada.parquet")
full_df = pd.read_csv("base/annotated_gold.csv") 
full_df = full_df[["avaliacao", "Comment Text"]]
full_df["label"] = full_df["avaliacao"].map(encode)
df_train, df_val = stratified_train_val_split(full_df, target_column="label")
df_train, df_test = stratified_train_val_split(df_train, target_column="label")

print("Tamanhos dos conjuntos:")
print(f"Treino: {len(df_train)}, {df_train.groupby(["label"]).count()}")
print(f"Validação: {len(df_val)}, {df_val.groupby(["label"]).count()}")
df_train.reset_index(drop=True, inplace = True)
df_val.reset_index(drop=True, inplace = True)

train_ds = Dataset.from_pandas(df_train)
test_ds = Dataset.from_pandas(df_test)
eval_ds = Dataset.from_pandas(df_val)

"""
Download the model weights  
"""


#!pip install hugginface-hub 
model_package = "PORTULAN/albertina-100m-portuguese-ptbr-encoder"
"""modelos maiores precisam de quantizacao 900m * 32 -> 28.8gb estimados na vram !!! . """
config = AutoConfig.from_pretrained(model_package,  num_labels = 3)
tokenizer = AutoTokenizer.from_pretrained( model_package) 

def tokenize_function(tkn):
    return lambda examples: tkn(
            examples["Comment Text"], 
            max_length=128, 
            truncation=True, 
            padding='max_length', 
            return_tensors='pt')
rm_cols = ["Comment Text"]
train_ds_tokenized = train_ds.map(tokenize_function(tokenizer), batched=True, remove_columns=rm_cols)
test_ds_tokenized = test_ds.map(tokenize_function(tokenizer), batched=True, remove_columns=rm_cols)
eval_ds_tokenized = eval_ds.map(tokenize_function(tokenizer), batched=True, remove_columns=rm_cols)

print(train_ds_tokenized.features)
model = AutoModelForSequenceClassification.from_pretrained(model_package, config = config) 
batch_size = 8
epochs = 5
learning_rate = 3e-05
steps_per_epoch = round(len(train_ds_tokenized) / batch_size)
print(len(train_ds_tokenized), len(train_ds_tokenized), steps_per_epoch)

model =model.float()
model.to(device)
output_dir = 'test_trainer'

training_args = TrainingArguments(
    output_dir='test_trainer',
    # overwrite_output_dir=True,
    eval_strategy='epoch',
    save_strategy ='epoch',
    per_device_train_batch_size = batch_size,
    per_device_eval_batch_size = batch_size,
    logging_steps=40,
    report_to="none",
    learning_rate=learning_rate,
    num_train_epochs = epochs,
    load_best_model_at_end = True,
    #   report_to='tensorboard', 
    )

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_ds_tokenized,
    eval_dataset=eval_ds_tokenized,
    compute_metrics=compute_metrics,
    # callbacks=[EarlyStoppingCallback(early_stopping_patience=3)]  # early_stopping_threshold=0.001
)

trainer.train()
trainer.save_model(output_dir)
tokenizer.save_pretrained(output_dir)
model.save_pretrained(output_dir, safe_serialization=False)

print("Arquivos salvos:")
print(os.listdir(output_dir))

trainer.evaluate()
p = trainer.predict(test_ds_tokenized)
pred_output = p[2]
print(pred_output['test_accuracy'], pred_output['test_f1-macro'])


predicoes = p[0].argmax(-1)
true_values = list(test_ds_tokenized['label'])
acc = accuracy_score(true_values, predicoes)
f1ma = f1_score(true_values, predicoes, average='macro')
print(f'Accuracy: {acc:.3f} \t F1-macro: {f1ma:.3f}')

cm = confusion_matrix(true_values, predicoes)
cm_display = ConfusionMatrixDisplay(confusion_matrix = cm, display_labels = list(labels(1)))
cm_display.plot()
plt.show()
