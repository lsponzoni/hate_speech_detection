import pandas as pd 
df = pd.read_parquet("base-instagram-separada-odio-lgbt-anotada.parquet")
df.drop_duplicates(subset=["Comment Text"], 
                   keep=False,
                   inplace=True) 
df.to_csv("php_server/data/annotated_gold.csv")
df.to_csv("base/annotated_gold.csv")
