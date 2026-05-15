#!/usr/bin/env python3
"""
generate_demo_data.py
Generates sample data files for testing the annotation system.
Run: python3 generate_demo_data.py
"""
import csv, json, os, random

os.makedirs('data', exist_ok=True)
os.makedirs('exports', exist_ok=True)

HATE_COLS  = ['assedio_insulto','ameaca_incitacao','patologizacao_pseudociencia',
              'transfobia','homofobia','lesbofobia','bifobia','intersexofobia',
              'lgbtfobia','racismo','gordofobia','intolerancia_religiosa',
              'misgendering_deadnaming','desumanizacao_animalizacao',
              'sexualizacao_assedio_sexual','panico_moral_criancas','desinformacao_genero']
EMOJI_COLS = ['emoji_negacao_identidade','emoji_violencia','emoji_desumanizacao',
              'emoji_morte','emoji_zombaria','emoji_positivo']

# ── sentences.csv (S) ─────────────────────────────────────────────────────
sample_sentences = [
    "Que post lindo, muito representativo!",
    "Pessoas trans merecem todo o respeito.",
    "Não concordo com essa visão de mundo.",
    "Isso é horrível, deveriam ser eliminados.",
    "Amo ver tanta diversidade nessa comunidade.",
    "Isso é contra a natureza, é uma doença.",
    "Precisamos de mais representatividade.",
    "Esses gays ficam empurrando a agenda deles.",
    "Que foto linda, parabéns!",
    "Lésbica não existe, é só falta de homem bom.",
    "Apoio completamente a comunidade LGBTQ+.",
    "Isso é desvio, precisam de tratamento.",
    "Que orgulho ver tanto amor!",
    "Homem com homem é nojo, me dá asco.",
    "Toda pessoa merece amor e respeito.",
    "Transvestite vai pra casa do diabo.",
    "Representatividade importa sim!",
    "Isso está destruindo as crianças, é abuso.",
    "Cada um com suas escolhas, respeito.",
    "Gordos não têm saúde, é culpa própria.",
]

with open('data/sentences.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['id', 'text'])
    for i, t in enumerate(sample_sentences * 50):  # 1000 rows
        w.writerow([f's{i+1:05d}', t])

print("✓ data/sentences.csv (1000 rows)")

# ── annotated_gold.csv (A) ────────────────────────────────────────────────
gold_data = [
    ('a0001', 'Que post lindo, muito representativo!', 'positivo', 0),
    ('a0002', 'Pessoas trans merecem todo o respeito.', 'positivo', 0),
    ('a0003', 'Isso é horrível, deveriam ser eliminados.', 'odio', 1),
    ('a0004', 'Não concordo com essa visão de mundo.', 'neutro', 0),
    ('a0005', 'Isso é contra a natureza, é uma doença.', 'odio', 1),
    ('a0006', 'Esses gays ficam empurrando a agenda deles.', 'odio', 1),
    ('a0007', 'Apoio completamente a comunidade LGBTQ+.', 'positivo', 0),
    ('a0008', 'Isso é desvio, precisam de tratamento.', 'odio', 1),
    ('a0009', 'Homem com homem é nojo, me dá asco.', 'odio', 1),
    ('a0010', 'Toda pessoa merece amor e respeito.', 'positivo', 0),
]

a_headers = ['id', 'Comment Text', 'Comment Date', 'Comment Likes', 'Has Replies',
             'Reply Count', 'avaliacao', 'has_emoji'] + HATE_COLS + EMOJI_COLS

with open('data/annotated_gold.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(a_headers)
    for gid, text, aval, has_emoji in gold_data:
        is_hate = 1 if aval == 'odio' else 0
        row = [gid, text, '2024-01-01', random.randint(0,100), 'Não', 0, aval, has_emoji]
        # Set some hate columns if hateful
        for col in HATE_COLS:
            row.append(random.randint(0,1) if is_hate else 0)
        for col in EMOJI_COLS:
            row.append(0)
        w.writerow(row)

print("✓ data/annotated_gold.csv (10 gold rows)")

# ── crowd_votes.json (C) initialized empty ────────────────────────────────
if not os.path.exists('data/crowd_votes.json'):
    with open('data/crowd_votes.json', 'w') as f:
        json.dump({}, f)
    print("✓ data/crowd_votes.json (empty)")
else:
    print("  data/crowd_votes.json already exists, skipping")

print("\nDone! Place these in your server/ directory.")
