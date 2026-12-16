<?php

declare(strict_types=1);

final class SseParser
{
    private string $buffer = '';
    public int $events = 0;
    public bool $done = false;
    public ?string $finishReason = null;

    public function feed(string $bytes): string
    {
        $this->buffer .= $bytes;
        $text = '';
        while (($end = strpos($this->buffer, "\n\n")) !== false) {
            $text .= $this->event(substr($this->buffer, 0, $end));
            $this->buffer = substr($this->buffer, $end + 2);
        }
        return $text;
    }

    private function event(string $block): string
    {
        $lines = array_filter(explode("\n", $block), fn (string $line): bool => str_starts_with($line, 'data:'));
        $data = implode("\n", array_map(fn (string $line): string => ltrim(substr($line, 5), ' '), $lines));
        if ($data === '') {
            return ''; // a comment such as ": keep-alive" carries no data
        }
        if ($data === '[DONE]') {
            $this->done = true;
            return '';
        }
        $this->events++;
        $choice = json_decode($data, true, flags: JSON_THROW_ON_ERROR)['choices'][0];
        $this->finishReason = $choice['finish_reason'] ?? $this->finishReason;
        return $choice['delta']['content'] ?? '';
    }
}

function chunk(string $content, ?string $finish = null): string
{
    $delta = $content === '' ? [] : ['content' => $content];
    return 'data: ' . json_encode(['choices' => [['index' => 0, 'delta' => $delta, 'finish_reason' => $finish]]]) . "\n\n";
}

function stream(SseParser $parser): void
{
    $error = '';
    $body = ['model' => getenv('LLM_MODEL'), 'stream' => true,
        'messages' => [['role' => 'user', 'content' => 'In one sentence: when will my refund arrive?']]];
    $curl = curl_init(rtrim((string) getenv('LLM_BASE_URL'), '/') . '/chat/completions');
    curl_setopt_array($curl, [CURLOPT_POSTFIELDS => json_encode($body, JSON_THROW_ON_ERROR), CURLOPT_CONNECTTIMEOUT => 10,
        CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . getenv('LLM_API_KEY'), 'Content-Type: application/json'],
        CURLOPT_LOW_SPEED_LIMIT => 1, CURLOPT_LOW_SPEED_TIME => 30, // abort when idle, not after a fixed total
        CURLOPT_WRITEFUNCTION => function ($curl, string $bytes) use ($parser, &$error): int {
            if (curl_getinfo($curl, CURLINFO_RESPONSE_CODE) !== 200) {
                $error .= $bytes;
            } else {
                echo $parser->feed($bytes);
            }
            return strlen($bytes);
        }]);
    if (!curl_exec($curl) || $error !== '') {
        fwrite(STDERR, 'Stream failed: ' . ($error !== '' ? trim(substr($error, 0, 300)) : curl_error($curl)) . PHP_EOL);
        exit(1);
    }
    echo PHP_EOL;
}

$parser = new SseParser();
if (in_array('--live', $argv, true)) {
    stream($parser);
} else {
    // A recorded stream, cut into 7-byte pieces the way a network may deliver it.
    $recorded = ": keep-alive\n\n" . chunk('Your refund ') . chunk('for invoice A-17 ') . chunk('was sent today.')
        . chunk('', 'stop') . "data: [DONE]\n\n";
    $pieces = str_split($recorded, 7);
    echo 'pieces: ' . count($pieces) . PHP_EOL . 'text: ' . implode('', array_map($parser->feed(...), $pieces)) . PHP_EOL;
}
echo "events: {$parser->events}, finish_reason: {$parser->finishReason}, done: " . var_export($parser->done, true) . PHP_EOL;
