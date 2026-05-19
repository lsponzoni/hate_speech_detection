import pandas as pd 

avaliacoes = ["odio", "neutro", "positivo"]
# return hates, positives or neutrals. 
       
parquet = pd.read_parquet("base-instagram-separada-odio-lgbt-anotada.parquet")
"""
Info do parquet 
"""
print(parquet) 
df = parquet.copy()
print(df.columns) 
"""
Exemplo   Colunas 
Comment Text                                   Eu quero
Comment Date                   2024-04-26T20:51:20.000Z
Comment Likes                                         1
Has Replies                                         Yes
Reply Count                                           1
avaliacao                                      positivo
has_emoji                                             0
dm_link                                               1
assedio_insulto                                       0
ameaca_incitacao                                      0
patologizacao_pseudociencia                           0
transfobia                                            0
homofobia                                             0
lesbofobia                                            0
bifobia                                               0
intersexofobia                                        0
lgbtfobia                                             0
racismo                                               0
gordofobia                                            0
intolerancia_religiosa                                0
misgendering_deadnaming                               0
desumanizacao_animalizacao                            0
sexualizacao_assedio_sexual                           0
panico_moral_criancas                                 0
desinformacao_genero                                  0
emoji_negacao_identidade                              0
emoji_violencia                                       0
emoji_desumanizacao                                   0
emoji_morte                                           0
emoji_zombaria                                        0
emoji_positivo                                        0
severidade_global                                     0
Tudo depois de avaliacao pode ser treinado para reconhecimento   
"""
print(df.info()) 
df = parquet.drop(columns=[
    "Comment Date", 
    "Comment Likes",
    "Has Replies", 
    "Reply Count"])
dups = df.duplicated()
print("Exatamente iguais?", dups.any(), "Quantos?", dups.sum() )
"""
Comentarios duplicados 
"""

training_dups = df["Comment Text"].duplicated()
print("Comentario duplicado", training_dups.sum()) 

same_comment = df[training_dups].groupby("Comment Text")
print(len(same_comment), "repeated.")


"""
Exemplos 
"""
df.iloc[1888]
df.iloc[1889]

"""
Comentarios inconsistentes na base se 
avaliacao positivo == avaliacao negativa 
avaliacao neutra tambem e um problema 
"""
for i, (comment, data) in enumerate(same_comment):
    print(comment, data.avaliacao.value_counts())

    # How to deal with this? in a dataset   
# por hora dropa os dados repetidos 
df.drop_duplicates(subset=["Comment Text"], 
                   keep=False,
                   inplace=True) 
