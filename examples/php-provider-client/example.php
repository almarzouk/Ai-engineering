<?php

declare(strict_types=1);

abstract class ProviderError extends RuntimeException {}
final class RateLimited extends ProviderError {}
final class ProviderFailed extends ProviderError {}
final class InvalidRequest extends ProviderError {}

final readonly class HttpResponse
{
    public function __construct(public int $status, public string $body, public array $headers = []) {}
}

final readonly class Completion
{
    public function __construct(public string $text, public string $finishReason, public int $tokens, public int $attempts) {}
}

final class LlmClient
{
    public array $log = [];
    /** @param Closure(array): HttpResponse $transport  @param Closure(int): void $sleep */
    public function __construct(private Closure $transport, private Closure $sleep, private int $maxAttempts = 3, private int $maxDelay = 30) {}

    public function complete(string $question): Completion
    {
        $body = ['model' => 'demo-model', 'messages' => [['role' => 'user', 'content' => $question]]];
        for ($attempt = 1; ; $attempt++) {
            $response = ($this->transport)($body);
            if ($response->status === 200) {
                $data = json_decode($response->body, true, flags: JSON_THROW_ON_ERROR);
                $choice = $data['choices'][0];
                return new Completion($choice['message']['content'], $choice['finish_reason'], $data['usage']['total_tokens'], $attempt);
            }
            $retryAfter = $response->headers['retry-after'] ?? '';
            $delay = ctype_digit($retryAfter) ? (int) $retryAfter : 2 ** ($attempt - 1);
            $error = $this->toError($response);
            if ($error instanceof InvalidRequest || $attempt === $this->maxAttempts || $delay > $this->maxDelay) {
                throw $error;
            }
            $this->log[] = "attempt {$attempt}: HTTP {$response->status}, wait {$delay}s";
            ($this->sleep)($delay);
        }
    }

    private function toError(HttpResponse $response): ProviderError
    {
        $message = json_decode($response->body, true)['error']['message'] ?? 'no error message';
        return match (true) {
            $response->status === 429 => new RateLimited($message, 429),
            $response->status >= 500 => new ProviderFailed($message, $response->status),
            default => new InvalidRequest($message, $response->status),
        };
    }
}

function scripted(HttpResponse ...$responses): Closure
{
    return function (array $body) use (&$responses): HttpResponse {
        return array_shift($responses) ?? throw new LogicException('Unexpected extra request');
    };
}

$ok = new HttpResponse(200, '{"choices": [{"message": {"content": "Invoice A-17 is paid."}, "finish_reason": "stop"}], "usage": {"total_tokens": 31}}');
$scenarios = [
    'recovers' => [new HttpResponse(429, '{"error": {"message": "Rate limit"}}', ['retry-after' => '5']), new HttpResponse(500, ''), $ok],
    'bad request' => [new HttpResponse(400, '{"error": {"message": "Unknown parameter: temprature"}}')],
    'gives up' => [new HttpResponse(503, ''), new HttpResponse(502, ''), new HttpResponse(503, '')],
];
foreach ($scenarios as $name => $responses) {
    $slept = 0;
    $client = new LlmClient(scripted(...$responses), function (int $seconds) use (&$slept): void { $slept += $seconds; });
    try {
        $result = $client->complete('Is invoice A-17 paid?');
        $outcome = "ok: {$result->text} ({$result->finishReason}, {$result->tokens} tokens, {$result->attempts} attempts)";
    } catch (ProviderError $error) {
        $outcome = $error::class . " ({$error->getCode()}): {$error->getMessage()}";
    }
    echo "[{$name}] slept {$slept}s", PHP_EOL, '  ', implode(PHP_EOL . '  ', [...$client->log, $outcome]), PHP_EOL;
}
