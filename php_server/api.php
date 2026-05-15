<?php
/**
 * Crowdsourcing Annotation API - Hate Speech Dataset
 * Servidor PHP 7+ para anotação coletiva de discurso de ódio
 */

header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, X-Annotator-ID');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(204);
    exit;
}

require_once 'config.php';
require_once 'DatasetManager.php';

$action = $_GET['action'] ?? '';

try {
    switch ($action) {
        case 'sample':
            handleSample();
            break;
        case 'submit':
            handleSubmit();
            break;
        case 'export':
            handleExport();
            break;
        case 'stats':
            handleStats();
            break;
        default:
            jsonResponse(['error' => 'Ação desconhecida'], 400);
    }
} catch (Exception $e) {
    jsonResponse(['error' => $e->getMessage()], 500);
}

/**
 * GET /api.php?action=sample&n=200
 * Returns 200 unannotated sentences from S + 3 gold sentences from A
 */
function handleSample() {
    $n = min((int)($_GET['n'] ?? 200), 500);
    $dm = new DatasetManager();

    $crowd = $dm->sampleFromS($n);   // prefer least-voted rows in C
    $gold  = $dm->sampleFromA(3);    // random gold sentences

    // Tag gold sentences so client knows, but HIDE label until validation
    $gold_tagged = array_map(function($row) {
        return array_merge($row, ['_is_gold' => true]);
    }, $gold);

    $sentences = array_merge($crowd, $gold_tagged);
    shuffle($sentences);

    jsonResponse([
        'sentences' => $sentences,
        'total'     => count($sentences),
        'crowd_n'   => count($crowd),
        'gold_n'    => count($gold),
    ]);
}

/**
 * POST /api.php?action=submit
 * Body: { annotator_id, annotations: [{id, _is_gold, avaliacao, ...}] }
 * Validates gold answers; if ≥2/3 correct, votes all crowd answers into C.
 */
function handleSubmit() {
    $body = json_decode(file_get_contents('php://input'), true);
    if (!$body || !isset($body['annotations'])) {
        jsonResponse(['error' => 'Payload inválido'], 400);
    }

    $annotator_id  = $body['annotator_id'] ?? 'anon_' . uniqid();
    $annotations   = $body['annotations'];

    $dm = new DatasetManager();

    // Separate gold from crowd
    $gold_annotations  = array_filter($annotations, fn($a) => !empty($a['_is_gold']));
    $crowd_annotations = array_filter($annotations, fn($a) => empty($a['_is_gold']));

    // Validate gold answers
    $gold_correct = 0;
    $gold_total   = count($gold_annotations);
    foreach ($gold_annotations as $ann) {
        $truth = $dm->getGoldLabel($ann['id']);
        if ($truth && strtolower($ann['avaliacao']) === strtolower($truth)) {
            $gold_correct++;
        }
    }

    $passed    = ($gold_total === 0) || ($gold_correct >= ceil($gold_total * 2 / 3));
    $accepted  = 0;

    if ($passed) {
        foreach ($crowd_annotations as $ann) {
            $dm->voteOnC($ann, $annotator_id);
            $accepted++;
        }
    }

    jsonResponse([
        'accepted'      => $passed,
        'gold_correct'  => $gold_correct,
        'gold_total'    => $gold_total,
        'votes_added'   => $accepted,
        'message'       => $passed
            ? "Obrigado! Suas $accepted anotações foram registradas."
            : "Suas respostas de controle de qualidade não passaram. Tente novamente com mais atenção.",
    ]);
}

/**
 * GET /api.php?action=export&format=csv|parquet
 * Compiles C votes into an aggregated annotated dataset and returns it.
 */
function handleExport() {
    $format = $_GET['format'] ?? 'csv';
    $dm = new DatasetManager();
    $dm->exportAggregated($format);
    // exportAggregated() sends headers + output and exits
}

/**
 * GET /api.php?action=stats
 */
function handleStats() {
    $dm = new DatasetManager();
    jsonResponse($dm->getStats());
}

function jsonResponse($data, $code = 200) {
    http_response_code($code);
    echo json_encode($data, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT);
    exit;
}
