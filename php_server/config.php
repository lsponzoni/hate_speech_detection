<?php
/**
 * Configuration - Crowdsourcing Annotation Server
 */

// ── Dataset paths ──────────────────────────────────────────────────────────
// S: sentences to be crowd-annotated (CSV with columns: id, text)
define('DATASET_S_PATH', __DIR__ . '/data/sentences.csv');

// C: crowd votes dataset (JSON file acting as a simple key-value store)
//    Structure: { "sentence_id": { "votes": { avaliacao: {odio:N, positivo:N, neutro:N}, column: {0:N, 1:N}, ... } } }
define('DATASET_C_PATH', __DIR__ . '/data/crowd_votes.json');

// A: gold annotated dataset (CSV - same columns as described in prompt)
define('DATASET_A_PATH', __DIR__ . '/data/annotated_gold.csv');

// ── Export output path ─────────────────────────────────────────────────────
define('EXPORT_DIR', __DIR__ . '/exports/');

// ── Hate speech columns ────────────────────────────────────────────────────
define('HATE_COLUMNS', [
    'assedio_insulto',
    'ameaca_incitacao',
    'patologizacao_pseudociencia',
    'transfobia',
    'homofobia',
    'lesbofobia',
    'bifobia',
    'intersexofobia',
    'lgbtfobia',
    'racismo',
    'gordofobia',
    'intolerancia_religiosa',
    'misgendering_deadnaming',
    'desumanizacao_animalizacao',
    'sexualizacao_assedio_sexual',
    'panico_moral_criancas',
    'desinformacao_genero',
]);

define('EMOJI_COLUMNS', [
    'emoji_negacao_identidade',
    'emoji_violencia',
    'emoji_desumanizacao',
    'emoji_morte',
    'emoji_zombaria',
    'emoji_positivo',
]);

define('ALL_VOTE_COLUMNS', array_merge(
    ['avaliacao', 'has_emoji'],
    HATE_COLUMNS,
    EMOJI_COLUMNS
));
