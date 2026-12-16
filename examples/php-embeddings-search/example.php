<?php

declare(strict_types=1);

final class VectorError extends InvalidArgumentException {}

/** @param list<float> $a @param list<float> $b */
function cosine(array $a, array $b): float
{
    if (count($a) !== count($b)) {
        throw new VectorError('dimension mismatch (' . count($a) . ' vs ' . count($b) . ')');
    }
    $dot = $normA = $normB = 0.0;
    foreach ($a as $i => $value) {
        $dot += $value * $b[$i];
        $normA += $value ** 2;
        $normB += $b[$i] ** 2;
    }
    if ($normA == 0.0 || $normB == 0.0) {
        throw new VectorError('zero vector');
    }
    return $dot / (sqrt($normA) * sqrt($normB));
}

/** @return array<string, float> the $k best ids with their scores, best first */
function topK(array $query, array $vectors, int $k): array
{
    $scores = [];
    foreach ($vectors as $id => $vector) {
        try {
            $scores[$id] = cosine($query, $vector);
        } catch (VectorError $error) {
            echo "skipped {$id}: {$error->getMessage()}", PHP_EOL;
        }
    }
    arsort($scores);
    return array_slice($scores, 0, $k, true);
}

function embed(array $texts): array
{
    $body = ['model' => getenv('LLM_EMBEDDING_MODEL'), 'input' => array_values($texts)];
    $curl = curl_init(rtrim((string) getenv('LLM_BASE_URL'), '/') . '/embeddings');
    curl_setopt_array($curl, [CURLOPT_POSTFIELDS => json_encode($body, JSON_THROW_ON_ERROR), CURLOPT_RETURNTRANSFER => true,
        CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . getenv('LLM_API_KEY'), 'Content-Type: application/json'],
        CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => 60]);
    $raw = curl_exec($curl);
    if ($raw === false || curl_getinfo($curl, CURLINFO_RESPONSE_CODE) !== 200) {
        fwrite(STDERR, 'Embedding request failed: ' . ($raw === false ? curl_error($curl) : trim(substr($raw, 0, 300))) . PHP_EOL);
        exit(1);
    }
    $data = json_decode($raw, true, flags: JSON_THROW_ON_ERROR)['data'];
    usort($data, fn (array $x, array $y): int => $x['index'] <=> $y['index']);
    return array_combine(array_keys($texts), array_column($data, 'embedding'));
}

$articles = [
    'refund-policy' => 'Refunds reach your card within 5 working days.',
    'shipping-times' => 'Parcels arrive in 2 to 4 days.',
    'invoice-copy' => 'Download a copy of any invoice from your account.',
    'empty-note' => '',
    'legacy-faq' => 'Old answer embedded with a previous model.',
];
$question = 'When will I get my money back?';
// Recorded tiny vectors. Real embeddings have hundreds or thousands of dimensions.
$vectors = in_array('--live', $argv, true) ? embed(array_filter([...$articles, 'query' => $question])) : [
    'refund-policy' => [0.9, 0.1, 0.0, 0.2],
    'shipping-times' => [0.1, 0.9, 0.2, 0.0],
    'invoice-copy' => [0.6, 0.0, 0.1, 0.7],
    'empty-note' => [0.0, 0.0, 0.0, 0.0],
    'legacy-faq' => [0.8, 0.2, 0.1],
    'query' => [0.8, 0.1, 0.0, 0.3],
];
$query = $vectors['query'];
unset($vectors['query']);
foreach (topK($query, $vectors, 2) as $id => $score) {
    printf("%.3f %s: %s\n", $score, $id, $articles[$id]);
}
