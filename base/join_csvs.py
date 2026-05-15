import pandas as pd 

compound = "base-geral-odio-lgbt.csv" 
csvs = ["base-instagram-separada-odio-lgbt.csv",
        "base-youtube-separada-odio-lgbt.csv", 
        "base-tiktok-separada-odio-lgbt.csv"]
csv_gold = "annotated_gold.csv"

df_gold = pd.read_csv(csv_gold)
dfs = [pd.read_csv(csv) for csv in csvs] 
big_df = pd.read_csv(compound)

df = pd.concat(dfs)
print(len(df))
print("Found duplicates", df.duplicated().sum())
df.drop_duplicates(subset=["text"], keep="first", inplace=True)
print("Drop duplicates, duplicates are now:", df.duplicated().sum())
print("Size now :", len(df))
contamined = df["text"].isin(df_gold["Comment Text"])
print("Also found in gold set", contamined.sum() ) 
df = df[~contamined]
print("Removed Golden, new size: ", len(df))
print(df.describe() ) 


df.to_csv("sentences.csv")
df.to_csv("../php_server/data/sentences.csv")

