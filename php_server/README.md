# Crowdsourcing de Anotação — Discurso de Ódio
## Código Não Binário

Sistema de anotação coletiva para classificação de discurso de ódio em comentários do Instagram.

---

## Estrutura de Arquivos

```
server/
├── api.php              ← API REST principal
├── config.php           ← Configurações e constantes
├── DatasetManager.php   ← Lógica de dados (S, C, A)
├── index.html           ← Webapp de anotação (abrindo no navegador)
├── admin.html           ← Painel de estatísticas e exportação
├── generate_demo_data.py← Gera dados de teste
├── data/
│   ├── sentences.csv       ← Dataset S: sentenças a anotar
│   ├── annotated_gold.csv  ← Dataset A: sentenças gold
│   └── crowd_votes.json    ← Dataset C: votos crowd (gerado automaticamente)
└── exports/            ← Arquivos exportados
```

---

## Instalação

### Pré-requisitos
- PHP 7.4+
- Servidor web (Apache / Nginx) ou `php -S localhost:8080`
- (Opcional) Python 3 + pandas + pyarrow para exportação Parquet

### Passo 1: Preparar datasets

Coloque seus arquivos CSV na pasta `data/`:

**`data/sentences.csv`** — Dataset S (sentenças para anotar)
```
id,text
s00001,"Texto do comentário aqui"
s00002,"Outro comentário"
```

**`data/annotated_gold.csv`** — Dataset A (gold, com rótulos)
Deve ter todas as colunas descritas na documentação:
```
id,Comment Text,Comment Date,Comment Likes,Has Replies,Reply Count,avaliacao,has_emoji,assedio_insulto,...
```

Para gerar dados de demonstração:
```bash
python3 generate_demo_data.py
```

### Passo 2: Configurar servidor

Edite `config.php` se necessário (caminhos dos datasets).

### Passo 3: Iniciar servidor

```bash
# Desenvolvimento local:
php -S localhost:8080

# Acesse:
# Anotação: http://localhost:8080/index.html
# Admin:    http://localhost:8080/admin.html
```

Para produção, use Apache ou Nginx com PHP-FPM.

### Passo 4 (opcional): Configurar no `index.html`

Linha no topo do `<script>`:
```js
const CONFIG = {
  API_BASE: 'https://seu-servidor.com/api.php',
  // ...
};
```

---

## API Endpoints

| Método | Parâmetros | Descrição |
|--------|-----------|-----------|
| `GET`  | `action=sample&n=200` | Retorna 200 + 3 sentenças |
| `POST` | `action=submit` | Recebe anotações, valida gold, vota em C |
| `GET`  | `action=export&format=csv` | Exporta agregado como CSV |
| `GET`  | `action=export&format=parquet` | Exporta como Parquet (requer Python) |
| `GET`  | `action=stats` | Estatísticas do dataset |

### Payload de submit (POST)
```json
{
  "annotator_id": "user_abc123",
  "annotations": [
    {
      "id": "s00001",
      "_is_gold": false,
      "avaliacao": "odio",
      "has_emoji": 0,
      "assedio_insulto": 1,
      "homofobia": 1,
      "transfobia": 0,
      ...
    }
  ]
}
```

### Resposta de submit
```json
{
  "accepted": true,
  "gold_correct": 2,
  "gold_total": 3,
  "votes_added": 198,
  "message": "Obrigado! Suas 198 anotações foram registradas."
}
```

---

## Lógica de Qualidade

1. Cada lote enviado contém **3 sentenças gold** (do dataset A, sem rótulo visível)
2. O anotador responde normalmente; o servidor valida se ≥ 2/3 estão corretas
3. Se aprovado: todos os votos crowd vão para C
4. Se reprovado: nenhum voto é registrado; o usuário é notificado

---

## Exportação

O dataset C é agregado por **votação majoritária** para cada coluna:
- `avaliacao`: moda dos votos (positivo / neutro / odio / nao_respondido)  
- Colunas binárias: 1 se maioria votou 1, senão 0
- `total_votes`: total de anotadores que avaliaram a sentença

---

## Funcionamento Offline

O webapp armazena sentenças em `localStorage`. Se ficar offline:
- Continua anotando com sentenças em cache
- Salva anotações localmente
- Faz upload automático ao reconectar

---

## Colunas do Dataset Exportado

`id, text, total_votes, avaliacao, has_emoji,`  
`assedio_insulto, ameaca_incitacao, patologizacao_pseudociencia,`  
`transfobia, homofobia, lesbofobia, bifobia, intersexofobia, lgbtfobia,`  
`racismo, gordofobia, intolerancia_religiosa, misgendering_deadnaming,`  
`desumanizacao_animalizacao, sexualizacao_assedio_sexual,`  
`panico_moral_criancas, desinformacao_genero,`  
`emoji_negacao_identidade, emoji_violencia, emoji_desumanizacao,`  
`emoji_morte, emoji_zombaria, emoji_positivo`
