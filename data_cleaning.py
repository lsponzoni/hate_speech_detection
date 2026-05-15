import pandas as pd 

HATE = "odio"
POSITIVE = "positivo"
NEUTRAL = "neutro"

AVALS = [HATE, POSITIVE, NEUTRAL]

def inconsistency_pessimistic(hates, positives, neutrals):
    if hates > 0: 
        return HATE
    elif positives > 0: 
        return POSITIVE
    else:  
        return NEUTRAL

def inconsistency_extremes(hates, positives, neutrals):
    if hates > positives and hates > neutrals: 
        return HATE 
    if positives > hates and positives > neutrals: 
        return POSITIVE 
    return NEUTRAL 

def inconsistency_max(hates, positives, neutrals):
    idx= [hates, positives, neutrals].argmax()
    return AVALS[idx] 

def deal_with_inconsistency(comment, data): 
    hates = data[data.avaliacao == HATE].count() 
    positives = data[data.avaliacao == POSITIVE].count() 
    neutrals = data[data.avaliacao == NEUTRAL].count() 
    return inconsistency_pessimistic(hates, positives, neutrals)

def remove_duplicates_and_inconsistencies(dataset):
    training_dups = df["Comment Text"].duplicated()
    same_comment = df[training_dups].groupby("Comment Text")
    merge_patch = np.zeros([len(same_comment), 2])

    for i, (comment, data) in enumerate(same_comment):
        new_label = deal_with_redundant_labeling(comment, data)
        merge_patch[i][0] = comment 
        merge_patch[i][1] = new_label 

def data_clean(): 
    pass 

if __main__: 
    parquet = pd.read_parquet("base-instagram-separada-odio-lgbt-anotada.parquet")
    df = parquet.copy()  
    # df = remove_duplicates_and_inconsistencies(df)
    df.to_csv("dados_para_treino.csv")
