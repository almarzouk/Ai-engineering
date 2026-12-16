<?php

declare(strict_types=1);

// PHP AI Support Desk: one provider client, one typed ticket, one allowed tool, one policy search.

abstract class DeskError extends RuntimeException {}
final class ConfigError extends DeskError {}
final class InvalidOutput extends DeskError {}
final class StepLimit extends DeskError {}
abstract class ProviderError extends DeskError {}
final class RateLimited extends ProviderError {}
final class ProviderFailed extends ProviderError {}
final class InvalidRequest extends ProviderError {}
final class InvalidResponse extends ProviderError {}
final class VectorError extends InvalidArgumentException {}

final readonly class HttpResponse
{
    public function __construct(public int $status, public string $body, public array $headers = []) {}
}

// Milestone 1: configuration, live transport, one request ---------------------------------------

final readonly class Config
{
    public function __construct(public string $baseUrl, public string $apiKey, public string $model, public ?string $embeddingModel = null) {}

    public static function fromEnv(): self
    {
        foreach (['LLM_BASE_URL', 'LLM_API_KEY', 'LLM_MODEL'] as $name) {
            if ((string) getenv($name) === '') {
                throw new ConfigError("Missing environment variable {$name}");
            }
        }
        return new self(rtrim((string) getenv('LLM_BASE_URL'), '/'), (string) getenv('LLM_API_KEY'), (string) getenv('LLM_MODEL'),
            getenv('LLM_EMBEDDING_MODEL') ?: null);
    }
}

/** @return Closure(array, ?Closure): HttpResponse a transport takes ['path' => ..., 'body' => ...] and an optional byte callback */
function curlTransport(Config $config): Closure
{
    return function (array $request, ?Closure $onBytes = null) use ($config): HttpResponse {
        $headers = [];
        $body = '';
        $curl = curl_init($config->baseUrl . $request['path']);
        curl_setopt_array($curl, [
            CURLOPT_POSTFIELDS => json_encode($request['body'], JSON_THROW_ON_ERROR),
            CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . $config->apiKey, 'Content-Type: application/json'],
            CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_LOW_SPEED_LIMIT => 1, CURLOPT_LOW_SPEED_TIME => 60,
            CURLOPT_HEADERFUNCTION => function ($curl, string $line) use (&$headers): int {
                if (str_contains($line, ':')) {
                    [$name, $value] = explode(':', $line, 2);
                    $headers[strtolower(trim($name))] = trim($value);
                }
                return strlen($line);
            },
            CURLOPT_WRITEFUNCTION => function ($curl, string $bytes) use (&$body, $onBytes): int {
                $body .= $bytes;
                if ($onBytes !== null && curl_getinfo($curl, CURLINFO_RESPONSE_CODE) === 200) {
                    $onBytes($bytes);
                }
                return strlen($bytes);
            },
        ]);
        if (curl_exec($curl) === false) {
            return new HttpResponse(0, curl_error($curl)); // status 0 means the network failed
        }
        return new HttpResponse(curl_getinfo($curl, CURLINFO_RESPONSE_CODE), $body, $headers);
    };
}

function summarize(array $choice): string
{
    return "answer: {$choice['message']['content']}\nfinish_reason: {$choice['finish_reason']}\ntokens: " . ($choice['usage']['total_tokens'] ?? '?');
}

// Milestone 2: a validated ticket -------------------------------------------------------------

enum Category: string { case Order = 'order'; case Billing = 'billing'; case Returns = 'returns'; case Other = 'other'; }

enum Urgency: string { case Low = 'low'; case Normal = 'normal'; case High = 'high'; }

final readonly class Ticket
{
    private const TYPES = ['category' => 'string', 'urgency' => 'string', 'order_id' => 'string|null'];

    public function __construct(public Category $category, public Urgency $urgency, public ?string $orderId) {}

    public static function schema(): array
    {
        return ['type' => 'object', 'required' => array_keys(self::TYPES), 'additionalProperties' => false, 'properties' => [
            'category' => ['type' => 'string', 'enum' => array_column(Category::cases(), 'value')],
            'urgency' => ['type' => 'string', 'enum' => array_column(Urgency::cases(), 'value')], 'order_id' => ['type' => ['string', 'null']]]];
    }

    public static function fromJson(string $json): self
    {
        try {
            $data = json_decode($json, true, flags: JSON_THROW_ON_ERROR);
        } catch (JsonException) {
            throw new InvalidOutput('not valid JSON');
        }
        if (!is_array($data) || array_is_list($data)) {
            throw new InvalidOutput('expected a JSON object');
        }
        if ($wrong = [...array_diff_key(self::TYPES, $data), ...array_diff_key($data, self::TYPES)]) {
            throw new InvalidOutput('wrong keys: ' . implode(', ', array_keys($wrong)));
        }
        foreach (self::TYPES as $key => $types) {
            if (!in_array(get_debug_type($data[$key]), explode('|', $types), true)) {
                throw new InvalidOutput("{$key} must be {$types}, got " . get_debug_type($data[$key]));
            }
        }
        $category = Category::tryFrom($data['category']) ?? throw new InvalidOutput("unknown category: {$data['category']}");
        $urgency = Urgency::tryFrom($data['urgency']) ?? throw new InvalidOutput("unknown urgency: {$data['urgency']}");
        if ($data['order_id'] !== null && preg_match('/^[A-Z]-\d{4}$/', $data['order_id']) !== 1) {
            throw new InvalidOutput("bad order id: {$data['order_id']}");
        }
        return new self($category, $urgency, $data['order_id']);
    }
}

function classify(LlmClient $client, string $message): Ticket
{
    $format = ['type' => 'json_schema', 'json_schema' => ['name' => 'ticket', 'strict' => true, 'schema' => Ticket::schema()]];
    $choice = $client->chat([
        ['role' => 'system', 'content' => 'Classify the customer message. Reply with JSON only.'],
        ['role' => 'user', 'content' => $message],
    ], ['response_format' => $format]);
    return Ticket::fromJson((string) ($choice['message']['content'] ?? ''));
}

// Milestone 3: streaming ----------------------------------------------------------------------

final class SseParser
{
    private string $buffer = '';
    public bool $done = false;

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
        $event = json_decode($data, true);
        return is_array($event) ? $event['choices'][0]['delta']['content'] ?? '' : throw new InvalidResponse('bad stream event');
    }
}

// Milestone 4: one provider client with typed errors and bounded retries ---------------------------

final class LlmClient
{
    public array $log = [];

    /** @param Closure(array, ?Closure): HttpResponse $transport  @param Closure(int): void $sleep */
    public function __construct(private Config $config, private Closure $transport, private Closure $sleep,
        private int $maxAttempts = 3, private int $maxDelay = 30) {}

    /** @return array{message: array, finish_reason: ?string, usage: array} the first choice */
    public function chat(array $messages, array $extra = []): array
    {
        $body = ['model' => $this->config->model, 'messages' => $messages] + $extra;
        $data = json_decode($this->send('/chat/completions', $body), true);
        $choice = $data['choices'][0] ?? null;
        isset($choice['message']) or throw new InvalidResponse('body is not a completion');
        return ['message' => $choice['message'], 'finish_reason' => $choice['finish_reason'] ?? 'stop', 'usage' => $data['usage'] ?? []];
    }

    /** @param Closure(string): void $onText called with each piece of text as it arrives */
    public function stream(array $messages, Closure $onText): string
    {
        $parser = new SseParser();
        $text = '';
        $body = ['model' => $this->config->model, 'messages' => $messages, 'stream' => true];
        $this->send('/chat/completions', $body, function (string $bytes) use ($parser, $onText, &$text): void {
            $piece = $parser->feed($bytes);
            if ($piece !== '') {
                $text .= $piece;
                $onText($piece);
            }
        });
        return $parser->done ? $text : throw new InvalidResponse('stream ended without [DONE]');
    }

    /** @param list<string> $texts @return list<list<float>> one vector per text, in order */
    public function embed(array $texts): array
    {
        $model = $this->config->embeddingModel ?? throw new ConfigError('Missing environment variable LLM_EMBEDDING_MODEL');
        $data = (json_decode($this->send('/embeddings', ['model' => $model, 'input' => array_values($texts)]), true) ?? [])['data'] ?? [];
        usort($data, fn (array $x, array $y): int => $x['index'] <=> $y['index']);
        return count($data) === count($texts) ? array_column($data, 'embedding') : throw new InvalidResponse('wrong number of embeddings');
    }

    private function send(string $path, array $body, ?Closure $onBytes = null): string
    {
        for ($attempt = 1; ; $attempt++) {
            $response = ($this->transport)(['path' => $path, 'body' => $body], $onBytes);
            if ($response->status === 200) {
                return $response->body;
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
        $message = json_decode($response->body, true)['error']['message'] ?? 'HTTP ' . $response->status;
        return match (true) {
            $response->status === 429 => new RateLimited($message, 429),
            $response->status >= 500 || $response->status === 0 => new ProviderFailed($message, $response->status),
            default => new InvalidRequest($message, $response->status),
        };
    }
}

// Milestone 5: one allowed tool -----------------------------------------------------------------

final readonly class ToolRegistry
{
    /** @param array<string, array{description: string, parameters: array, handler: Closure}> $tools tool name => definition */
    public function __construct(private array $tools) {}

    public function schemas(): array
    {
        return array_map(fn (string $name, array $tool): array => ['type' => 'function', 'function' => [
            'name' => $name, 'description' => $tool['description'], 'parameters' => $tool['parameters']]], array_keys($this->tools), $this->tools);
    }

    public function call(string $name, string $arguments): string
    {
        $tool = $this->tools[$name] ?? null;
        $args = json_decode($arguments, true);
        $result = match (true) {
            $tool === null => ['error' => "unknown tool: {$name}"],
            !is_array($args) => ['error' => 'arguments are not a JSON object'],
            ($missing = array_diff($tool['parameters']['required'], array_keys($args))) !== [] => ['error' => 'missing: ' . implode(', ', $missing)],
            default => $tool['handler']($args),
        };
        return json_encode($result, JSON_THROW_ON_ERROR);
    }
}

/** The only tool the desk offers. It returns three fields and never the customer's email. */
function orderTools(array $orders): ToolRegistry
{
    return new ToolRegistry(['lookup_order' => [
        'description' => 'Look up an order by its id.',
        'parameters' => ['type' => 'object', 'properties' => ['order_id' => ['type' => 'string']], 'required' => ['order_id']],
        'handler' => fn (array $args): array => array_intersect_key($orders[$args['order_id']] ?? ['error' => 'order not found'],
            array_flip(['status', 'shipped_on', 'eta', 'error'])),
    ]]);
}

function runAgent(LlmClient $client, ToolRegistry $tools, string $question, Closure $out, int $maxSteps = 3): string
{
    $messages = [['role' => 'system', 'content' => 'Use lookup_order to read order data, then state the order facts briefly.'],
        ['role' => 'user', 'content' => $question]];
    for ($step = 1; $step <= $maxSteps; $step++) {
        $choice = $client->chat($messages, ['tools' => $tools->schemas()]);
        $messages[] = $choice['message'];
        if ($choice['finish_reason'] !== 'tool_calls') {
            return (string) ($choice['message']['content'] ?? throw new InvalidOutput('empty answer'));
        }
        foreach ($choice['message']['tool_calls'] ?? [] as $call) {
            $result = $tools->call($call['function']['name'], $call['function']['arguments']);
            $out("tool: {$call['function']['name']} {$call['function']['arguments']} -> {$result}\n");
            $messages[] = ['role' => 'tool', 'tool_call_id' => $call['id'], 'content' => $result];
        }
    }
    throw new StepLimit("No answer within {$maxSteps} steps");
}

// Milestone 6: policy search with an abstention threshold --------------------------------------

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

/** @return array<string, float> the $k best ids with their scores, best first; unusable vectors are skipped */
function topK(array $query, array $vectors, int $k): array
{
    $scores = [];
    foreach ($vectors as $id => $vector) {
        try {
            $scores[$id] = cosine($query, $vector);
        } catch (VectorError) { // an unusable vector never wins
        }
    }
    arsort($scores);
    return array_slice($scores, 0, $k, true);
}

/** @return array{id: string, score: float}|null null when nothing is similar enough */
function bestPolicy(array $query, array $policies, float $minScore = 0.75): ?array
{
    $top = topK($query, array_map(fn (array $policy): array => $policy['vector'], $policies), 1);
    $id = array_key_first($top);
    return $id === null || $top[$id] < $minScore ? null : ['id' => (string) $id, 'score' => $top[$id]];
}

final class SupportDesk
{
    public const REFUSAL = 'I cannot answer this from the shop policies. A human agent will follow up.';

    public function __construct(private LlmClient $client, private ToolRegistry $tools, private array $policies) {}

    /** @param Closure(string): void $out receives every line and every streamed piece */
    public function handle(string $message, Closure $out): string
    {
        $ticket = classify($this->client, $message);
        $out("ticket: {$ticket->category->value}, {$ticket->urgency->value}, order=" . ($ticket->orderId ?? 'none') . "\n");
        $facts = $ticket->orderId === null ? 'none'
            : runAgent($this->client, $this->tools, "Customer message: {$message}\nOrder id: {$ticket->orderId}", $out);
        $match = bestPolicy($this->client->embed([$message])[0], $this->policies);
        if ($match === null) {
            $out('reply: ' . self::REFUSAL . "\n");
            return self::REFUSAL;
        }
        $out(sprintf("policy: %s (%.3f)\nreply: ", $match['id'], $match['score']));
        $reply = $this->client->stream([
            ['role' => 'system', 'content' => "Answer in two sentences. Use only this policy and these order facts.\n"
                . "Policy: {$this->policies[$match['id']]['text']}\nOrder facts: {$facts}"],
            ['role' => 'user', 'content' => $message],
        ], $out);
        $out("\n");
        return $reply;
    }
}

// Milestone 7: recorded responses and a scripted transport -------------------------------------

/** @param list<array> $recording items with a "type": chat, embedding or stream */
function recordedReplies(array $recording): array
{
    $sse = fn (string $text): string => 'data: ' . json_encode(['choices' => [['delta' => ['content' => $text]]]]) . "\n\n";
    return array_map(fn (array $item): HttpResponse => new HttpResponse(200, match ($item['type']) {
        'chat' => json_encode(['choices' => [['index' => 0, 'finish_reason' => $item['finish_reason'] ?? 'stop', 'message' => $item['message']]],
            'usage' => ['total_tokens' => 30]], JSON_THROW_ON_ERROR),
        'embedding' => json_encode(['data' => [['index' => 0, 'embedding' => $item['vector']]]], JSON_THROW_ON_ERROR),
        'stream' => implode('', array_map($sse, $item['chunks'])) . "data: [DONE]\n\n",
    }), $recording);
}

/** Replies from a script and records every request. An unscripted request fails loudly. */
final class ScriptedTransport
{
    public array $sent = [];

    /** @param list<HttpResponse|Throwable> $replies what is left of the script */
    public function __construct(public array $replies = []) {}

    public function __invoke(array $request, ?Closure $onBytes = null): HttpResponse
    {
        $this->sent[] = $request;
        $reply = array_shift($this->replies) ?? throw new LogicException("Unexpected request to {$request['path']}");
        if ($reply instanceof Throwable) {
            throw $reply;
        }
        if ($onBytes !== null && $reply->status === 200) {
            array_map($onBytes, str_split($reply->body, 7)); // a network delivers small pieces
        }
        return $reply;
    }
}

function loadJson(string $name): array
{
    return json_decode((string) file_get_contents(dirname(__DIR__, 2) . "/datasets/php-support-desk/{$name}.json"), true, flags: JSON_THROW_ON_ERROR);
}

function main(array $argv): int
{
    $words = array_values(array_filter(array_slice($argv, 1), fn (string $arg): bool => !str_starts_with($arg, '--')));
    $message = $words[0] ?? 'Where is my order A-1001?';
    try {
        $policies = loadJson('policies');
        $tools = orderTools(loadJson('orders'));
        if (array_intersect(['--live', '--ask'], $argv) !== []) {
            $config = Config::fromEnv();
            $client = new LlmClient($config, curlTransport($config), fn (int $seconds) => sleep($seconds));
            if (in_array('--ask', $argv, true)) {
                echo summarize($client->chat([['role' => 'user', 'content' => $message]])), PHP_EOL;
                return 0;
            }
            foreach ($client->embed(array_column($policies, 'text')) as $i => $vector) {
                $policies[array_keys($policies)[$i]]['vector'] = $vector; // vectors must come from the same model as the query
            }
        } else {
            $recordings = loadJson('recordings');
            if (!isset($recordings[$message])) {
                fwrite(STDERR, 'No recording for this message. Try: ' . implode(' | ', array_keys($recordings)) . PHP_EOL);
                return 1;
            }
            $config = new Config('', '', 'demo-model', 'demo-embedding');
            $client = new LlmClient($config, (new ScriptedTransport(recordedReplies($recordings[$message])))(...), fn (int $seconds) => null);
        }
        (new SupportDesk($client, $tools, $policies))->handle($message, function (string $text): void { echo $text; });
        return 0;
    } catch (DeskError | JsonException $error) {
        fwrite(STDERR, $error::class . ': ' . $error->getMessage() . PHP_EOL);
        return 1;
    }
}

if (PHP_SAPI === 'cli' && realpath($_SERVER['SCRIPT_FILENAME'] ?? '') === __FILE__) {
    exit(main($argv));
}
