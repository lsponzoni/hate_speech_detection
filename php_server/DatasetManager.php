<?php
/**
 * DatasetManager
 * Handles reading S, C, A datasets and writing votes to C.
 */
class DatasetManager {

    /** @var array  id => [avaliacao, hate_cols...] */
    private $goldIndex = [];

    /** @var array  crowd votes, loaded from JSON */
    private $crowdVotes = [];

    public function __construct() {
        $this->loadCrowdVotes();
        $this->buildGoldIndex();
    }

    // ─────────────────────────────────────────────────────────────────────
    // SAMPLING
    // ─────────────────────────────────────────────────────────────────────

    /**
     * Sample $n sentences from S, preferring those with fewer votes in C.
     */
    public function sampleFromS(int $n): array {
        $rows = $this->readCSV(DATASET_S_PATH);
        if (empty($rows)) return [];

        // Attach vote counts
        foreach ($rows as &$row) {
            $id = $row['id'];
            $row['_vote_count'] = isset($this->crowdVotes[$id])
                ? ($this->crowdVotes[$id]['_total_votes'] ?? 0)
                : 0;
        }
        unset($row);

        // Sort by vote count ascending (prefer least-voted)
        usort($rows, fn($a, $b) => $a['_vote_count'] <=> $b['_vote_count']);

        // Take up to $n, then strip internal field
        $selected = array_slice($rows, 0, $n);
        foreach ($selected as &$row) {
            unset($row['_vote_count']);
            $row['_is_gold'] = false;
        }
        return $selected;
    }

    /**
     * Sample $n random gold sentences from A.
     * Returns only id + text (labels hidden from client).
     */
    public function sampleFromA(int $n): array {
        $rows = $this->readCSV(DATASET_A_PATH);
        if (empty($rows)) return [];

        shuffle($rows);
        $selected = array_slice($rows, 0, $n);

        // Send only id + text to avoid leaking labels
        return array_map(fn($r) => [
            'id'   => $r['id'],
            'text' => $r['Comment Text'] ?? $r['text'] ?? '',
        ], $selected);
    }

    // ─────────────────────────────────────────────────────────────────────
    // GOLD VALIDATION
    // ─────────────────────────────────────────────────────────────────────

    public function getGoldLabel(string $id): ?string {
        return $this->goldIndex[$id]['avaliacao'] ?? null;
    }

    private function buildGoldIndex(): void {
        $rows = $this->readCSV(DATASET_A_PATH);
        foreach ($rows as $row) {
            if (isset($row['id'])) {
                $this->goldIndex[$row['id']] = $row;
            }
        }
    }

    // ─────────────────────────────────────────────────────────────────────
    // VOTING
    // ─────────────────────────────────────────────────────────────────────

    /**
     * Record one annotator's vote for a sentence into C.
     */
    public function voteOnC(array $annotation, string $annotator_id): void {
        $id = $annotation['id'] ?? null;
        if (!$id) return;

        if (!isset($this->crowdVotes[$id])) {
            $this->crowdVotes[$id] = ['_total_votes' => 0, '_annotators' => []];
        }

        // Prevent double-voting from same annotator
        if (in_array($annotator_id, $this->crowdVotes[$id]['_annotators'] ?? [])) {
            return;
        }

        $this->crowdVotes[$id]['_annotators'][] = $annotator_id;
        $this->crowdVotes[$id]['_total_votes']   = ($this->crowdVotes[$id]['_total_votes'] ?? 0) + 1;

        // Vote on avaliacao
        $avaliacao = $annotation['avaliacao'] ?? 'nao_respondido';
        $this->crowdVotes[$id]['avaliacao'][$avaliacao] = 
            ($this->crowdVotes[$id]['avaliacao'][$avaliacao] ?? 0) + 1;

        // Vote on has_emoji
        $has_emoji = isset($annotation['has_emoji']) ? (int)$annotation['has_emoji'] : 0;
        $this->crowdVotes[$id]['has_emoji'][$has_emoji] =
            ($this->crowdVotes[$id]['has_emoji'][$has_emoji] ?? 0) + 1;

        // Vote on all categorical columns
        $all_cols = array_merge(HATE_COLUMNS, EMOJI_COLUMNS);
        foreach ($all_cols as $col) {
            if (isset($annotation[$col])) {
                $val = (int)$annotation[$col];
                $this->crowdVotes[$id][$col][$val] =
                    ($this->crowdVotes[$id][$col][$val] ?? 0) + 1;
            }
        }

        $this->saveCrowdVotes();
    }

    // ─────────────────────────────────────────────────────────────────────
    // EXPORT
    // ─────────────────────────────────────────────────────────────────────

    /**
     * Aggregate C votes using majority and export as CSV or Parquet.
     */
    public function exportAggregated(string $format): void {
        $sentences = $this->readCSV(DATASET_S_PATH);
        $indexed   = [];
        foreach ($sentences as $row) {
            $indexed[$row['id']] = $row;
        }

        $aggregated = [];
        foreach ($this->crowdVotes as $id => $votes) {
            if (!isset($indexed[$id])) continue;
            $row = [
                'id'          => $id,
                'text'        => $indexed[$id]['text'] ?? '',
                'total_votes' => $votes['_total_votes'] ?? 0,
                'avaliacao'   => $this->majorityVote($votes['avaliacao'] ?? []),
                'has_emoji'   => $this->majorityVoteBinary($votes['has_emoji'] ?? []),
            ];
            foreach (array_merge(HATE_COLUMNS, EMOJI_COLUMNS) as $col) {
                $row[$col] = $this->majorityVoteBinary($votes[$col] ?? []);
            }
            $aggregated[] = $row;
        }

        if (empty($aggregated)) {
            header('Content-Type: application/json');
            echo json_encode(['error' => 'Nenhum dado para exportar ainda.']);
            exit;
        }

        if (!is_dir(EXPORT_DIR)) mkdir(EXPORT_DIR, 0755, true);

        if ($format === 'parquet') {
            $this->exportParquet($aggregated);
        } else {
            $this->exportCSV($aggregated);
        }
    }

    private function majorityVote(array $votes): string {
        if (empty($votes)) return 'nao_respondido';
        arsort($votes);
        return (string)array_key_first($votes);
    }

    private function majorityVoteBinary(array $votes): int {
        if (empty($votes)) return 0;
        $ones  = $votes[1] ?? 0;
        $zeros = $votes[0] ?? 0;
        return $ones > $zeros ? 1 : 0;
    }

    private function exportCSV(array $data): void {
        $filename = 'crowd_aggregated_' . date('Ymd_His') . '.csv';
        $filepath = EXPORT_DIR . $filename;

        $fp = fopen($filepath, 'w');
        fprintf($fp, "\xEF\xBB\xBF"); // UTF-8 BOM
        fputcsv($fp, array_keys($data[0]));
        foreach ($data as $row) {
            fputcsv($fp, $row);
        }
        fclose($fp);

        header('Content-Type: text/csv; charset=utf-8');
        header('Content-Disposition: attachment; filename="' . $filename . '"');
        readfile($filepath);
        exit;
    }

    private function exportParquet(array $data): void {
        // PHP doesn't have native Parquet support in PHP 7.
        // We generate a Python script and run it if Python + pandas + pyarrow are available.
        $json_tmp = tempnam(sys_get_temp_dir(), 'crowd_') . '.json';
        file_put_contents($json_tmp, json_encode($data, JSON_UNESCAPED_UNICODE));

        $filename = 'crowd_aggregated_' . date('Ymd_His') . '.parquet';
        $outpath  = EXPORT_DIR . $filename;

        $py = <<<PYTHON
import json, sys
try:
    import pandas as pd
    data = json.load(open(sys.argv[1]))
    df = pd.DataFrame(data)
    df.to_parquet(sys.argv[2], index=False)
    print("ok")
except Exception as e:
    print("error:" + str(e))
PYTHON;

        $py_tmp = tempnam(sys_get_temp_dir(), 'parq_') . '.py';
        file_put_contents($py_tmp, $py);
        $output = shell_exec("python3 $py_tmp $json_tmp $outpath 2>&1");
        unlink($py_tmp);
        unlink($json_tmp);

        if (!is_file($outpath) || strpos($output ?? '', 'error') !== false) {
            // Fallback to CSV
            $this->exportCSV($data);
            return;
        }

        header('Content-Type: application/octet-stream');
        header('Content-Disposition: attachment; filename="' . $filename . '"');
        readfile($outpath);
        exit;
    }

    // ─────────────────────────────────────────────────────────────────────
    // STATS
    // ─────────────────────────────────────────────────────────────────────

    public function getStats(): array {
        $s_rows = $this->readCSV(DATASET_S_PATH);
        $a_rows = $this->readCSV(DATASET_A_PATH);

        $vote_counts = array_map(fn($v) => $v['_total_votes'] ?? 0, $this->crowdVotes);
        $total_votes = array_sum($vote_counts);

        return [
            'sentences_total'   => count($s_rows),
            'sentences_voted'   => count($this->crowdVotes),
            'sentences_unvoted' => count($s_rows) - count($this->crowdVotes),
            'gold_total'        => count($a_rows),
            'total_votes_cast'  => $total_votes,
            'avg_votes_per_sentence' => count($this->crowdVotes) > 0
                ? round($total_votes / count($this->crowdVotes), 2)
                : 0,
        ];
    }

    // ─────────────────────────────────────────────────────────────────────
    // HELPERS
    // ─────────────────────────────────────────────────────────────────────

    private function readCSV(string $path): array {
        if (!file_exists($path)) return [];

        $rows    = [];
        $headers = [];

        $fp = fopen($path, 'r');
        // Skip UTF-8 BOM
        $bom = fread($fp, 3);
        if ($bom !== "\xEF\xBB\xBF") rewind($fp);

        while (($line = fgetcsv($fp, 0, ',')) !== false) {
            if (empty($headers)) {
                $headers = $line;
                continue;
            }
            if (count($line) !== count($headers)) continue;
            $rows[] = array_combine($headers, $line);
        }
        fclose($fp);
        return $rows;
    }

    private function loadCrowdVotes(): void {
        if (!file_exists(DATASET_C_PATH)) {
            $this->crowdVotes = [];
            return;
        }
        $json = file_get_contents(DATASET_C_PATH);
        $this->crowdVotes = json_decode($json, true) ?? [];
    }

    private function saveCrowdVotes(): void {
        $dir = dirname(DATASET_C_PATH);
        if (!is_dir($dir)) mkdir($dir, 0755, true);
        file_put_contents(
            DATASET_C_PATH,
            json_encode($this->crowdVotes, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT),
            LOCK_EX
        );
    }
}
