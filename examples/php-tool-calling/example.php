<?php

declare(strict_types=1);

// Two recorded model turns: first it asks for tools, then it answers from their results.
const RECORDED = <<<'JSON'
[{"finish_reason": "tool_calls", "message": {"role": "assistant", "content": null, "tool_calls": [
   {"id": "call_1", "type": "function", "function": {"name": "get_invoice", "arguments": "{\"invoice_id\": \"A-17\"}"}},
   {"id": "call_2", "type": "function", "function": {"name": "cancel_order", "arguments": "{\"order_id\": \"O-9\"}"}}]}},
 {"finish_reason": "stop", "message": {"role": "assistant", "content": "Invoice A-17 was paid on 2026-03-02. I cannot cancel orders."}}]
JSON;

final readonly class Tool
{
    public function __construct(public string $description, public array $parameters, public Closure $handler) {}
}

final readonly class ToolRegistry
{
    /** @param array<string, Tool> $tools tool name => tool */
    public function __construct(private array $tools) {}

    public function schemas(): array
    {
        return array_map(fn (string $name, Tool $tool): array => ['type' => 'function', 'function' => [
            'name' => $name, 'description' => $tool->description, 'parameters' => $tool->parameters]], array_keys($this->tools), $this->tools);
    }

    public function call(string $name, string $arguments): string
    {
        $tool = $this->tools[$name] ?? null;
        $args = json_decode($arguments, true);
        $result = match (true) {
            $tool === null => ['error' => "unknown tool: {$name}"],
            !is_array($args) => ['error' => 'arguments are not a JSON object'],
            ($missing = array_diff($tool->parameters['required'], array_keys($args))) !== [] => ['error' => 'missing: ' . implode(', ', $missing)],
            default => ($tool->handler)($args),
        };
        return json_encode($result, JSON_THROW_ON_ERROR);
    }
}

function runAgent(Closure $model, ToolRegistry $tools, string $question, int $maxSteps = 4): string
{
    $messages = [['role' => 'system', 'content' => 'You are a billing support agent.'], ['role' => 'user', 'content' => $question]];
    for ($step = 1; $step <= $maxSteps; $step++) {
        $choice = $model($messages, $tools->schemas())['choices'][0];
        $messages[] = $choice['message'];
        if ($choice['finish_reason'] !== 'tool_calls') {
            echo "step {$step}: answer after " . count($messages) . ' messages', PHP_EOL;
            return $choice['message']['content'];
        }
        foreach ($choice['message']['tool_calls'] as $call) {
            $result = $tools->call($call['function']['name'], $call['function']['arguments']);
            echo "step {$step}: {$call['function']['name']} {$call['function']['arguments']} -> {$result}", PHP_EOL;
            $messages[] = ['role' => 'tool', 'tool_call_id' => $call['id'], 'content' => $result];
        }
    }
    throw new RuntimeException("No answer within {$maxSteps} steps");
}

function liveModel(array $messages, array $tools): array
{
    $curl = curl_init(rtrim((string) getenv('LLM_BASE_URL'), '/') . '/chat/completions');
    curl_setopt_array($curl, [CURLOPT_RETURNTRANSFER => true, CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => 60,
        CURLOPT_POSTFIELDS => json_encode(['model' => getenv('LLM_MODEL'), 'messages' => $messages, 'tools' => $tools], JSON_THROW_ON_ERROR),
        CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . getenv('LLM_API_KEY'), 'Content-Type: application/json']]);
    $raw = curl_exec($curl);
    if ($raw === false || curl_getinfo($curl, CURLINFO_RESPONSE_CODE) !== 200) {
        fwrite(STDERR, 'Request failed: ' . ($raw === false ? curl_error($curl) : trim(substr($raw, 0, 300))) . PHP_EOL);
        exit(1);
    }
    return json_decode($raw, true, flags: JSON_THROW_ON_ERROR);
}

$invoices = ['A-17' => ['status' => 'paid', 'paid_on' => '2026-03-02']];
$tools = new ToolRegistry(['get_invoice' => new Tool('Look up an invoice by its id.',
    ['type' => 'object', 'properties' => ['invoice_id' => ['type' => 'string']], 'required' => ['invoice_id']],
    fn (array $args): array => $invoices[$args['invoice_id']] ?? ['error' => 'invoice not found'])]);
$turns = json_decode(RECORDED, true, flags: JSON_THROW_ON_ERROR);
$model = in_array('--live', $argv, true) ? liveModel(...)
    : function (array $messages, array $tools) use (&$turns): array { return ['choices' => [array_shift($turns)]]; };
echo 'answer: ' . runAgent($model, $tools, 'Is invoice A-17 paid? Also cancel order O-9.'), PHP_EOL;
