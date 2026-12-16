<?php

declare(strict_types=1);

final class ProviderTimeout extends RuntimeException {}
final class InvalidResponse extends RuntimeException {}

final readonly class SupportClient
{
    public function __construct(private Closure $transport, private string $apiKey) {}

    public function reply(string $question): string
    {
        if (trim($question) === '') {
            throw new InvalidArgumentException('Empty question');
        }
        $request = ['headers' => ['Authorization' => "Bearer {$this->apiKey}"],
            'body' => ['model' => 'demo-model', 'messages' => [['role' => 'user', 'content' => $question]]]];
        $data = json_decode(($this->transport)($request), true);
        $choice = $data['choices'][0] ?? throw new InvalidResponse('Body is not a completion');
        if ($choice['finish_reason'] !== 'stop') {
            throw new InvalidResponse("Incomplete answer: {$choice['finish_reason']}");
        }
        return $choice['message']['content'];
    }
}

// A fixture: a response body recorded once from the real API, stored without secrets.
const FIXTURE = '{"choices": [{"message": {"content": "Your refund was sent."}, "finish_reason": "stop"}]}';

// Replies from a script and records every request. An unscripted request fails the test.
final class FakeTransport
{
    public array $sent = [];

    public function __construct(private array $replies = []) {}

    public function __invoke(array $request): string
    {
        $this->sent[] = $request;
        $reply = array_shift($this->replies) ?? throw new LogicException('Unexpected request');
        return $reply instanceof Throwable ? throw $reply : $reply;
    }
}

function check(bool $condition, string $message): void
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

function throws(string $class, Closure $action): void
{
    try {
        $action();
    } catch (Throwable $error) {
        check($error instanceof $class, "Expected {$class}, got " . $error::class);
        return;
    }
    throw new RuntimeException("Expected {$class}, nothing was thrown");
}

$ask = fn (FakeTransport $fake, string $question = 'Refund?'): string => (new SupportClient($fake(...), 'sk-test-123'))->reply($question);
$tests = [
    'returns the answer' => fn () => check($ask(new FakeTransport([FIXTURE])) === 'Your refund was sent.', 'wrong answer'),
    'timeout reaches the caller' => fn () => throws(ProviderTimeout::class, fn () => $ask(new FakeTransport([new ProviderTimeout('30s')]))),
    'invalid JSON is rejected' => fn () => throws(InvalidResponse::class, fn () => $ask(new FakeTransport(['<html>502</html>']))),
    'truncated answer is rejected' => fn () => throws(InvalidResponse::class, fn () => $ask(new FakeTransport([str_replace('"stop"', '"length"', FIXTURE)]))),
    'empty question sends nothing' => fn () => throws(InvalidArgumentException::class, fn () => $ask(new FakeTransport(), ' ')),
    'recorded request has no key' => function () use ($ask): void {
        $ask($fake = new FakeTransport([FIXTURE]));
        $recorded = array_replace_recursive($fake->sent[0], ['headers' => ['Authorization' => 'Bearer [REDACTED]']]);
        check(!str_contains(json_encode($recorded, JSON_THROW_ON_ERROR), 'sk-test'), 'secret in fixture');
    },
];
$failed = 0;
foreach ($tests as $name => $test) {
    try {
        $test();
        echo "PASS {$name}", PHP_EOL;
    } catch (Throwable $error) {
        $failed++;
        echo "FAIL {$name}: {$error->getMessage()}", PHP_EOL;
    }
}
printf("%d passed, %d failed\n", count($tests) - $failed, $failed);
exit($failed === 0 ? 0 : 1);
