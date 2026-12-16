<?php

declare(strict_types=1);

// Starter for the PHP AI Support Desk. Fill in the TODO bodies one milestone at a time.
// Check your work: DESK_FILE=projects/php-support-desk/starter.php php projects/php-support-desk/tests.php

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
        // TODO: read LLM_BASE_URL, LLM_API_KEY and LLM_MODEL (and the optional LLM_EMBEDDING_MODEL).
        // Throw ConfigError("Missing environment variable NAME") for the first one that is empty. Trim the trailing slash of the URL.
        throw new LogicException('TODO');
    }
}

/** @return Closure(array, ?Closure): HttpResponse a transport takes ['path' => ..., 'body' => ...] and an optional byte callback */
function curlTransport(Config $config): Closure
{
    // TODO: return a closure that POSTs the JSON body to baseUrl . path with the Bearer key, collects the headers
    // (lower-case names) and the body, calls $onBytes with each piece while the status is 200,
    // and returns HttpResponse(0, curl_error(...)) when the network fails.
    throw new LogicException('TODO');
}

function summarize(array $choice): string
{
    // TODO: return "answer: ...\nfinish_reason: ...\ntokens: N" from a choice returned by LlmClient::chat().
    throw new LogicException('TODO');
}

// Milestone 2: a validated ticket -------------------------------------------------------------

enum Category: string { case Order = 'order'; case Billing = 'billing'; case Returns = 'returns'; case Other = 'other'; }

enum Urgency: string { case Low = 'low'; case Normal = 'normal'; case High = 'high'; }

final readonly class Ticket
{
    public function __construct(public Category $category, public Urgency $urgency, public ?string $orderId) {}

    public static function schema(): array
    {
        // TODO: a strict JSON schema: three required keys, additionalProperties false, enums for category and urgency, order_id string or null.
        throw new LogicException('TODO');
    }

    public static function fromJson(string $json): self
    {
        // TODO: decode and throw InvalidOutput for invalid JSON, a non-object, wrong or extra keys, wrong types,
        // an unknown category or urgency, and an order id that does not match /^[A-Z]-\d{4}$/.
        throw new LogicException('TODO');
    }
}

function classify(LlmClient $client, string $message): Ticket
{
    // TODO: call $client->chat() with response_format json_schema (strict) and parse the content with Ticket::fromJson().
    throw new LogicException('TODO');
}

// Milestone 3: streaming ----------------------------------------------------------------------

final class SseParser
{
    public bool $done = false;

    public function feed(string $bytes): string
    {
        // TODO: buffer the bytes, split events on a blank line, ignore comments, return the new text,
        // set $done on "data: [DONE]" and throw InvalidResponse for a broken event.
        throw new LogicException('TODO');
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
        // TODO: POST /chat/completions through send(), validate the body, throw InvalidResponse when it is not a completion.
        throw new LogicException('TODO');
    }

    /** @param Closure(string): void $onText called with each piece of text as it arrives */
    public function stream(array $messages, Closure $onText): string
    {
        // TODO: send with 'stream' => true and a byte callback that feeds an SseParser. Throw InvalidResponse without [DONE].
        throw new LogicException('TODO');
    }

    /** @param list<string> $texts @return list<list<float>> one vector per text, in order */
    public function embed(array $texts): array
    {
        // TODO: POST /embeddings, sort the data by index, check the count. No embedding model means ConfigError.
        throw new LogicException('TODO');
    }

    private function send(string $path, array $body, ?Closure $onBytes = null): string
    {
        // TODO: call the transport. Return the body on 200. Retry 429, 5xx and status 0 with retry-after or 1, 2, 4 seconds,
        // stop at maxAttempts or when the delay is above maxDelay, never retry InvalidRequest. Log each wait in $this->log.
        throw new LogicException('TODO');
    }
}

// Milestone 5: one allowed tool -----------------------------------------------------------------

final readonly class ToolRegistry
{
    /** @param array<string, array{description: string, parameters: array, handler: Closure}> $tools tool name => definition */
    public function __construct(private array $tools) {}

    public function schemas(): array
    {
        // TODO: return the tools in the chat "tools" format.
        throw new LogicException('TODO');
    }

    public function call(string $name, string $arguments): string
    {
        // TODO: return a JSON string. Unknown tool, bad arguments and missing arguments become {"error": "..."}, not exceptions.
        throw new LogicException('TODO');
    }
}

/** The only tool the desk offers. It returns three fields and never the customer's email. */
function orderTools(array $orders): ToolRegistry
{
    // TODO: one tool, lookup_order, that returns only status, shipped_on and eta, or an error for an unknown id.
    throw new LogicException('TODO');
}

function runAgent(LlmClient $client, ToolRegistry $tools, string $question, Closure $out, int $maxSteps = 3): string
{
    // TODO: loop: ask the model, run each tool call, append role=tool messages, stop on a normal answer.
    // Write "tool: name arguments -> result" lines to $out. Throw StepLimit when the budget runs out.
    throw new LogicException('TODO');
}

// Milestone 6: policy search with an abstention threshold --------------------------------------

/** @param list<float> $a @param list<float> $b */
function cosine(array $a, array $b): float
{
    // TODO: throw VectorError for different sizes and for a zero vector, otherwise return dot / (norm a * norm b).
    throw new LogicException('TODO');
}

/** @return array<string, float> the $k best ids with their scores, best first; unusable vectors are skipped */
function topK(array $query, array $vectors, int $k): array
{
    // TODO: score every vector, skip the ones that raise VectorError, sort best first, keep $k.
    throw new LogicException('TODO');
}

/** @return array{id: string, score: float}|null null when nothing is similar enough */
function bestPolicy(array $query, array $policies, float $minScore = 0.75): ?array
{
    // TODO: use topK() on the policy vectors and return null when the best score is below $minScore.
    throw new LogicException('TODO');
}

final class SupportDesk
{
    public const REFUSAL = 'I cannot answer this from the shop policies. A human agent will follow up.';

    public function __construct(private LlmClient $client, private ToolRegistry $tools, private array $policies) {}

    /** @param Closure(string): void $out receives every line and every streamed piece */
    public function handle(string $message, Closure $out): string
    {
        // TODO: classify, run the agent only when the ticket has an order id, embed the message and find a policy.
        // Refuse with REFUSAL (no more model calls) when no policy matches, otherwise stream the reply.
        throw new LogicException('TODO');
    }
}

// Milestone 7: recorded responses and a scripted transport -------------------------------------

/** @param list<array> $recording items with a "type": chat, embedding or stream */
function recordedReplies(array $recording): array
{
    // TODO: turn each recorded item into an HttpResponse(200, ...) with the real response shape (chat, embedding or SSE stream).
    throw new LogicException('TODO');
}

/** Replies from a script and records every request. An unscripted request fails loudly. */
final class ScriptedTransport
{
    public array $sent = [];

    /** @param list<HttpResponse|Throwable> $replies what is left of the script */
    public function __construct(public array $replies = []) {}

    public function __invoke(array $request, ?Closure $onBytes = null): HttpResponse
    {
        // TODO: record the request, take the next reply (LogicException when none is left), throw it if it is a Throwable,
        // and feed the body to $onBytes in 7-byte pieces when the status is 200.
        throw new LogicException('TODO');
    }
}

function loadJson(string $name): array
{
    return json_decode((string) file_get_contents(dirname(__DIR__, 2) . "/datasets/php-support-desk/{$name}.json"), true, flags: JSON_THROW_ON_ERROR);
}

function main(array $argv): int
{
    $message = $argv[1] ?? 'Where is my order A-1001?';
    // TODO: build the client (recorded replies by default, curlTransport with --live), run SupportDesk::handle() and print the output.
    echo "Starter ready. Message: {$message}", PHP_EOL, 'Policies loaded: ' . count(loadJson('policies')), PHP_EOL;
    return 0;
}

if (PHP_SAPI === 'cli' && realpath($_SERVER['SCRIPT_FILENAME'] ?? '') === __FILE__) {
    exit(main($argv));
}
