#!pip install hugginface-hub 

"""
Download the model weights  
"""
import torch
from transformers import AutoModelForMaskedLM, AutoTokenizer

model_package = "PORTULAN/albertina-100m-portuguese-ptbr-encoder"
"""modelos maiores precisam de quantizacao 900m * 32 -> 28.8gb estimados na vram !!! . """

tokenizer = AutoTokenizer.from_pretrained( model_package ) 
model = AutoModelForMaskedLM(
        model_package, 
        device_map="auto",
        attn_implementation="sdpa"
        )    
"""
Download the dataset 
"""
# from datasets import load_dataset
# dataset = load_dataset("Veronyka/base-dados-odio-lgbtqia", data_files= "base-instagram-separada-odio-lgbt-anotada.parquet")

"""
Exemplo de inferencia 
"""
inputs = tokenizer("Plants create [MASK] through a process known as photosynthesis.", 
                   return_tensors="pt",
                  ).to(model.device) 
with torch.no_grad():
    outputs = model(**inputs)
    predictions = outputs.logits 

masked_index = torch.where(inputs["input_ids"] == tokenizer.mask_token_id)[1]
predicted_token_id = predictions[0, masked_index].argmax(dim=-1)
predicted_token = tokenizer.decode(predicted_token_id)

print(f"The predicted token is: {predicted_token}")
