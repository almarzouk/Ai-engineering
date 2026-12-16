<?php

declare(strict_types=1);

// Run: php projects/php-support-desk/tests.php
// To test your own work: DESK_FILE=projects/php-support-desk/starter.php php projects/php-support-desk/tests.php
require getenv('DESK_FILE') ?: __DIR__ . '/desk.php';

function check(bool $condition, string $message): void
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

function throws(string $class, Closure $action, string $contains = ''): void
{
    try {
        $action();
    } catch (Throwable $error) {
        check($error instanceof $class, "Expected {$class}, got " . $error::class . ': ' . $error->getMessage());
        check(str_contains($error->getMessage(), $contains), "Message '{$error->getMessage()}' lacks '{$contains}'");
        return;
    }
    throw new RuntimeException("Expected {$class}, nothing was thrown");
}

const DEMO = new Config('http://example.test/v1', 'sk-test-123', 'demo-model', 'demo-embedding');

/** @return array{LlmClient, ScriptedTransport, ArrayObject} the client, its fake transport and the recorded sleeps */
function clientFor(array $replies, int $maxAttempts = 3): array
{
    $fake = new ScriptedTransport($replies);
    $sleeps = new ArrayObject();
    $client = new LlmClient(DEMO, $fake(...), function (int $seconds) use ($sleeps): void { $sleeps[] = $seconds; }, $maxAttempts);
    return [$client, $fake, $sleeps];
}

function chatReply(string $content, string $finish = 'stop'): HttpResponse
{
    return recordedReplies([['type' => 'chat', 'finish_reason' => $finish, 'message' => ['role' => 'assistant', 'content' => $content]]])[0];
}

function toolCallReply(string $name, string $arguments): HttpResponse
{
    return recordedReplies([['type' => 'chat', 'finish_reason' => 'tool_calls', 'message' => ['role' => 'assistant', 'content' => null,
        'tool_calls' => [['id' => 'call_1', 'type' => 'function', 'function' => ['name' => $name, 'arguments' => $arguments]]]]]])[0];
}

function errorReply(int $status, array $headers = [], string $message = 'oops'): HttpResponse
{
    return new HttpResponse($status, json_encode(['error' => ['message' => $message]]), $headers);
}

function desk(array $replies): array
{
    [$client, $fake] = clientFor($replies);
    return [new SupportDesk($client, orderTools(loadJson('orders')), loadJson('policies')), $fake];
}

function run(SupportDesk $desk, string $message): string
{
    $output = '';
    $desk->handle($message, function (string $text) use (&$output): void { $output .= $text; });
    return $output;
}

$ticketJson = '{"category": "order", "urgency": "high", "order_id": "A-1001"}';
$recordings = loadJson('recordings');
$tests = [
    // Milestone 1: configuration and the first call
    'config reads the three variables' => function (): void {
        foreach (['LLM_BASE_URL' => 'http://x.test/v1/', 'LLM_API_KEY' => 'k', 'LLM_MODEL' => 'm'] as $name => $value) {
            putenv("{$name}={$value}");
        }
        $config = Config::fromEnv();
        check($config->baseUrl === 'http://x.test/v1' && $config->model === 'm', 'wrong config');
    },
    'config names the missing variable' => function (): void {
        putenv('LLM_API_KEY');
        throws(ConfigError::class, fn () => Config::fromEnv(), 'LLM_API_KEY');
    },
    'chat sends model and messages, never the key' => function (): void {
        [$client, $fake] = clientFor([chatReply('Hi')]);
        $choice = $client->chat([['role' => 'user', 'content' => 'Hello']]);
        check($choice['message']['content'] === 'Hi' && $choice['usage']['total_tokens'] === 30, 'wrong choice');
        check($fake->sent[0]['path'] === '/chat/completions' && $fake->sent[0]['body']['model'] === 'demo-model', 'wrong request');
        check(!str_contains(json_encode($fake->sent), 'sk-test'), 'secret in request');
    },
    'summarize prints answer, reason and tokens' => function (): void {
        [$client] = clientFor([chatReply('Pay by the due date.')]);
        check(summarize($client->chat([])) === "answer: Pay by the due date.\nfinish_reason: stop\ntokens: 30", 'wrong summary');
    },
    // Milestone 2: typed output
    'valid ticket becomes a typed object' => function () use ($ticketJson): void {
        $ticket = Ticket::fromJson($ticketJson);
        check($ticket->category === Category::Order && $ticket->urgency === Urgency::High && $ticket->orderId === 'A-1001', 'wrong ticket');
    },
    'order id may be null' => fn () => check(Ticket::fromJson('{"category": "other", "urgency": "low", "order_id": null}')->orderId === null, 'not null'),
    'wrong type is rejected' => fn () => throws(InvalidOutput::class,
        fn () => Ticket::fromJson('{"category": "order", "urgency": 2, "order_id": null}'), 'urgency must be string'),
    'extra key is rejected' => fn () => throws(InvalidOutput::class,
        fn () => Ticket::fromJson('{"category": "order", "urgency": "low", "order_id": null, "note": "x"}'), 'note'),
    'missing key is rejected' => fn () => throws(InvalidOutput::class, fn () => Ticket::fromJson('{"category": "order"}'), 'urgency'),
    'unknown category is rejected' => fn () => throws(InvalidOutput::class,
        fn () => Ticket::fromJson('{"category": "legal", "urgency": "low", "order_id": null}'), 'unknown category'),
    'malformed order id is rejected' => fn () => throws(InvalidOutput::class,
        fn () => Ticket::fromJson('{"category": "order", "urgency": "low", "order_id": "1001"}'), 'bad order id'),
    'invalid JSON is rejected' => fn () => throws(InvalidOutput::class, fn () => Ticket::fromJson('Sure! Here is the ticket'), 'not valid JSON'),
    'classify asks for the strict schema' => function () use ($ticketJson): void {
        [$client, $fake] = clientFor([chatReply($ticketJson)]);
        check(classify($client, 'Where is A-1001?')->orderId === 'A-1001', 'wrong ticket');
        $format = $fake->sent[0]['body']['response_format']['json_schema'];
        check($format['strict'] === true && $format['schema']['additionalProperties'] === false, 'schema is not strict');
    },
    // Milestone 3: streaming
    'sse parser rebuilds text from 7-byte pieces' => function (): void {
        $parser = new SseParser();
        $body = ": keep-alive\n\n" . recordedReplies([['type' => 'stream', 'chunks' => ['Your refund ', 'was sent.']]])[0]->body;
        $text = implode('', array_map($parser->feed(...), str_split($body, 7)));
        check($text === 'Your refund was sent.' && $parser->done, "got '{$text}'");
    },
    'stream calls back for each piece' => function (): void {
        [$client, $fake] = clientFor(recordedReplies([['type' => 'stream', 'chunks' => ['Hello ', 'world']]]));
        $pieces = [];
        $text = $client->stream([['role' => 'user', 'content' => 'Hi']], function (string $piece) use (&$pieces): void { $pieces[] = $piece; });
        check($text === 'Hello world' && $pieces === ['Hello ', 'world'] && $fake->sent[0]['body']['stream'] === true, 'wrong stream');
    },
    'stream without [DONE] is rejected' => function (): void {
        [$client] = clientFor([new HttpResponse(200, 'data: {"choices": [{"delta": {"content": "Hi"}}]}' . "\n\n")]);
        throws(InvalidResponse::class, fn () => $client->stream([], fn (string $piece) => null), '[DONE]');
    },
    'stream error status reaches no callback' => function (): void {
        [$client] = clientFor([errorReply(400, [], 'Unknown parameter')]);
        $calls = 0;
        throws(InvalidRequest::class, fn () => $client->stream([], function () use (&$calls): void { $calls++; }), 'Unknown parameter');
        check($calls === 0, 'callback ran');
    },
    // Milestone 4: provider client
    'retries 429 and 500 then succeeds' => function (): void {
        [$client, $fake, $sleeps] = clientFor([errorReply(429, ['retry-after' => '5']), errorReply(500), chatReply('ok')]);
        check($client->chat([])['message']['content'] === 'ok' && count($fake->sent) === 3 && $sleeps->getArrayCopy() === [5, 2], 'wrong retries');
    },
    'bad request is not retried' => function (): void {
        [$client, $fake] = clientFor([errorReply(400, [], 'Unknown parameter: temprature')]);
        throws(InvalidRequest::class, fn () => $client->chat([]), 'temprature');
        check(count($fake->sent) === 1, 'retried a 400');
    },
    'gives up after the attempt budget' => function (): void {
        [$client, $fake, $sleeps] = clientFor([errorReply(503), errorReply(502), errorReply(503)]);
        throws(ProviderFailed::class, fn () => $client->chat([]));
        check(count($fake->sent) === 3 && $sleeps->getArrayCopy() === [1, 2], 'wrong budget');
    },
    'long retry-after is not waited for' => function (): void {
        [$client, , $sleeps] = clientFor([errorReply(429, ['retry-after' => '600'])]);
        throws(RateLimited::class, fn () => $client->chat([]));
        check(count($sleeps) === 0, 'slept');
    },
    'network failure is a provider failure' => function (): void {
        [$client] = clientFor([new HttpResponse(0, 'timeout'), new HttpResponse(0, 'timeout'), new HttpResponse(0, 'timeout')]);
        throws(ProviderFailed::class, fn () => $client->chat([]), 'HTTP 0');
    },
    'non-completion body is rejected' => function (): void {
        [$client] = clientFor([new HttpResponse(200, '<html>502</html>')]);
        throws(InvalidResponse::class, fn () => $client->chat([]));
    },
    'embed keeps the order of the texts' => function (): void {
        $body = json_encode(['data' => [['index' => 1, 'embedding' => [0.5, 1.5]], ['index' => 0, 'embedding' => [1.5, 0.5]]]]);
        [$client, $fake] = clientFor([new HttpResponse(200, $body)]);
        check($client->embed(['a', 'b']) === [[1.5, 0.5], [0.5, 1.5]] && $fake->sent[0]['path'] === '/embeddings', 'wrong order');
    },
    // Milestone 5: one allowed tool
    'agent calls the tool and answers' => function (): void {
        [$client, $fake] = clientFor([toolCallReply('lookup_order', '{"order_id": "A-1001"}'), chatReply('Shipped.')]);
        $out = '';
        $answer = runAgent($client, orderTools(loadJson('orders')), 'Where is A-1001?', function (string $text) use (&$out): void { $out .= $text; });
        $toolMessage = end($fake->sent[1]['body']['messages']);
        check($answer === 'Shipped.' && $toolMessage['role'] === 'tool' && $toolMessage['tool_call_id'] === 'call_1', 'wrong loop');
        check(str_contains($toolMessage['content'], '"status":"shipped"') && !str_contains($out . $toolMessage['content'], 'example.test'), 'leaked fields');
    },
    'tool that is not allowed gets an error result' => function (): void {
        [$client, $fake] = clientFor([toolCallReply('cancel_order', '{"order_id": "A-1001"}'), chatReply('I cannot cancel orders.')]);
        runAgent($client, orderTools(loadJson('orders')), 'Cancel A-1001', fn (string $text) => null);
        check(str_contains(end($fake->sent[1]['body']['messages'])['content'], 'unknown tool: cancel_order'), 'tool ran');
    },
    'bad tool arguments are reported to the model' => function (): void {
        $tools = orderTools(loadJson('orders'));
        check($tools->call('lookup_order', '{}') === '{"error":"missing: order_id"}', 'missing not reported');
        check($tools->call('lookup_order', 'nope') === '{"error":"arguments are not a JSON object"}', 'bad JSON not reported');
        check($tools->call('lookup_order', '{"order_id": "Z-0000"}') === '{"error":"order not found"}', 'unknown order not reported');
    },
    'agent stops when the step budget runs out' => function (): void {
        $call = toolCallReply('lookup_order', '{"order_id": "A-1001"}');
        [$client, $fake] = clientFor([$call, $call, $call, $call]);
        throws(StepLimit::class, fn () => runAgent($client, orderTools(loadJson('orders')), 'x', fn (string $text) => null, 3));
        check(count($fake->sent) === 3, 'ran too many steps');
    },
    // Milestone 6: policy search
    'cosine scores direction' => function (): void {
        check(abs(cosine([1.0, 0.0], [2.0, 0.0]) - 1.0) < 1e-9 && abs(cosine([1.0, 0.0], [0.0, 3.0])) < 1e-9, 'wrong score');
    },
    'cosine rejects zero vectors and mismatched sizes' => function (): void {
        throws(VectorError::class, fn () => cosine([0.0, 0.0], [1.0, 0.0]), 'zero vector');
        throws(VectorError::class, fn () => cosine([1.0, 0.0], [1.0]), 'dimension mismatch');
    },
    'topK skips unusable vectors' => function (): void {
        $top = topK([1.0, 0.0], ['a' => [0.0, 1.0], 'zero' => [0.0, 0.0], 'short' => [1.0], 'b' => [1.0, 0.1]], 2);
        check(array_keys($top) === ['b', 'a'], 'wrong ranking');
    },
    'bestPolicy picks the closest policy' => function (): void {
        $best = bestPolicy([0.8, 0.1, 0.1, 0.3], loadJson('policies'));
        check($best !== null && $best['id'] === 'refund-policy', 'wrong policy');
    },
    'bestPolicy abstains below the threshold' => fn () => check(bestPolicy([0.0, 0.1, -0.2, 0.9], loadJson('policies')) === null, 'did not abstain'),
    'desk refuses without calling the model again' => function () use ($recordings): void {
        [$desk, $fake] = desk(recordedReplies($recordings['What is the meaning of life?']));
        $output = run($desk, 'What is the meaning of life?');
        check(str_contains($output, SupportDesk::REFUSAL) && count($fake->sent) === 2 && $fake->replies === [], 'did not abstain');
    },
    'desk stops on invalid classification' => function (): void {
        [$desk, $fake] = desk([chatReply('Sorry, I cannot help')]);
        throws(InvalidOutput::class, fn () => run($desk, 'Hello'));
        check(count($fake->sent) === 1, 'continued after bad output');
    },
    // Milestone 7: recorded responses and fakes
    'scripted transport fails on an unscripted request' => function (): void {
        [$client] = clientFor([]);
        throws(LogicException::class, fn () => $client->chat([]), 'Unexpected request to /chat/completions');
    },
    'every recording runs end to end and is fully consumed' => function () use ($recordings): void {
        foreach ($recordings as $message => $recording) {
            [$desk, $fake] = desk(recordedReplies($recording));
            $output = run($desk, $message);
            check($fake->replies === [] && str_contains($output, 'reply: '), "recording not consumed: {$message}");
            check(!str_contains(json_encode($fake->sent), 'example.test'), "private field in a request: {$message}");
        }
    },
    'order question uses the tool and the shipping policy' => function () use ($recordings): void {
        [$desk, $fake] = desk(recordedReplies($recordings['Where is my order A-1001?']));
        $output = run($desk, 'Where is my order A-1001?');
        check(str_contains($output, 'tool: lookup_order') && str_contains($output, 'policy: shipping-times (0.990)'), $output);
        check(count($fake->sent) === 5 && $fake->sent[4]['body']['stream'] === true, 'wrong request count');
        check(str_contains($fake->sent[4]['body']['messages'][0]['content'], 'Orders ship within 1 working day'), 'policy missing from prompt');
    },
    'unknown order is answered without inventing data' => function () use ($recordings): void {
        [$desk] = desk(recordedReplies($recordings['Where is order A-9999?']));
        check(str_contains(run($desk, 'Where is order A-9999?'), '{"error":"order not found"}'), 'tool error missing');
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
