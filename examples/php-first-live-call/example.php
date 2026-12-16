<?php

declare(strict_types=1);

// Recorded from a real call. It lets the lesson run offline and shows the response shape.
const RECORDED = <<<'JSON'
{"id": "chatcmpl-demo", "object": "chat.completion", "model": "demo-model",
 "choices": [{"index": 0, "finish_reason": "stop",
   "message": {"role": "assistant", "content": "A due date is the last day to pay the invoice without a penalty."}}],
 "usage": {"prompt_tokens": 27, "completion_tokens": 16, "total_tokens": 43}}
JSON;

function env(string $name): string
{
    $value = getenv($name);
    if ($value === false || $value === '') {
        fwrite(STDERR, "Missing environment variable {$name}" . PHP_EOL);
        exit(1);
    }
    return $value;
}

function buildRequest(string $question): array
{
    return [
        'model' => getenv('LLM_MODEL') ?: 'demo-model',
        'messages' => [
            ['role' => 'system', 'content' => 'Answer in one short sentence.'],
            ['role' => 'user', 'content' => $question],
        ],
    ];
}

function send(array $body): string
{
    $curl = curl_init(rtrim(env('LLM_BASE_URL'), '/') . '/chat/completions');
    curl_setopt_array($curl, [
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => json_encode($body, JSON_THROW_ON_ERROR),
        CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . env('LLM_API_KEY'), 'Content-Type: application/json'],
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_CONNECTTIMEOUT => 10,
        CURLOPT_TIMEOUT => 60,
    ]);
    $raw = curl_exec($curl);
    if ($raw === false) {
        fwrite(STDERR, 'Network error: ' . curl_error($curl) . PHP_EOL);
        exit(1);
    }
    $status = curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
    if ($status !== 200) {
        fwrite(STDERR, "HTTP {$status}: " . trim(substr($raw, 0, 300)) . PHP_EOL);
        exit(1);
    }
    return $raw;
}

function summarize(array $response): string
{
    $choice = $response['choices'][0];
    $usage = $response['usage'];
    return "answer: {$choice['message']['content']}\n"
        . "finish_reason: {$choice['finish_reason']}\n"
        . "tokens: {$usage['prompt_tokens']} in + {$usage['completion_tokens']} out";
}

$body = buildRequest('What is the due date on an invoice?');
$raw = in_array('--live', $argv, true) ? send($body) : RECORDED;
$response = json_decode($raw, true, flags: JSON_THROW_ON_ERROR);
echo summarize($response), PHP_EOL;
