<?php

declare(strict_types=1);

enum Category: string
{
    case Billing = 'billing';
    case Shipping = 'shipping';
    case Other = 'other';
}

final class InvalidOutput extends RuntimeException {}

final readonly class TicketTriage
{
    private const TYPES = ['category' => 'string', 'urgent' => 'bool', 'summary' => 'string'];
    public function __construct(public Category $category, public bool $urgent, public string $summary) {}

    public static function schema(): array
    {
        return ['type' => 'object', 'required' => array_keys(self::TYPES), 'additionalProperties' => false,
            'properties' => ['category' => ['type' => 'string', 'enum' => array_column(Category::cases(), 'value')],
                'urgent' => ['type' => 'boolean'], 'summary' => ['type' => 'string']]];
    }

    public static function fromJson(string $json): self
    {
        $data = json_decode($json, true, flags: JSON_THROW_ON_ERROR);
        if (!is_array($data) || array_is_list($data)) {
            throw new InvalidOutput('expected a JSON object');
        }
        if ($missing = array_diff_key(self::TYPES, $data)) {
            throw new InvalidOutput('missing keys: ' . implode(', ', array_keys($missing)));
        }
        if ($extra = array_diff_key($data, self::TYPES)) {
            throw new InvalidOutput('unexpected keys: ' . implode(', ', array_keys($extra)));
        }
        foreach (self::TYPES as $key => $type) {
            if (get_debug_type($data[$key]) !== $type) {
                throw new InvalidOutput("{$key} must be {$type}, got " . get_debug_type($data[$key]));
            }
        }
        $category = Category::tryFrom($data['category']) ?? throw new InvalidOutput("unknown category: {$data['category']}");
        return new self($category, $data['urgent'], $data['summary']);
    }
}

// Recorded message contents from the model, before any parsing.
const RECORDED = [
    'valid' => '{"category": "billing", "urgent": true, "summary": "Charged twice for invoice A-17"}',
    'wrong type' => '{"category": "billing", "urgent": "yes", "summary": "Charged twice"}',
    'extra key' => '{"category": "shipping", "urgent": false, "summary": "Late parcel", "priority": 2}',
];

function askModel(string $message): string
{
    $format = ['type' => 'json_schema', 'json_schema' => ['name' => 'ticket_triage', 'strict' => true, 'schema' => TicketTriage::schema()]];
    $body = ['model' => getenv('LLM_MODEL'), 'response_format' => $format, 'messages' => [
        ['role' => 'system', 'content' => 'Triage the customer message. Reply with JSON only.'], ['role' => 'user', 'content' => $message]]];
    $curl = curl_init(rtrim((string) getenv('LLM_BASE_URL'), '/') . '/chat/completions');
    curl_setopt_array($curl, [CURLOPT_POSTFIELDS => json_encode($body, JSON_THROW_ON_ERROR), CURLOPT_RETURNTRANSFER => true,
        CURLOPT_HTTPHEADER => ['Authorization: Bearer ' . getenv('LLM_API_KEY'), 'Content-Type: application/json'],
        CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => 60]);
    $raw = curl_exec($curl);
    if ($raw === false || curl_getinfo($curl, CURLINFO_RESPONSE_CODE) !== 200) {
        fwrite(STDERR, 'Request failed: ' . ($raw === false ? curl_error($curl) : trim(substr($raw, 0, 300))) . PHP_EOL);
        exit(1);
    }
    return json_decode($raw, true, flags: JSON_THROW_ON_ERROR)['choices'][0]['message']['content'];
}

$outputs = in_array('--live', $argv, true) ? ['live' => askModel('I was charged twice for invoice A-17. Fix it today.')] : RECORDED;
foreach ($outputs as $label => $content) {
    try {
        $triage = TicketTriage::fromJson($content);
        echo "{$label}: {$triage->category->value}, urgent=" . var_export($triage->urgent, true) . ", {$triage->summary}", PHP_EOL;
    } catch (InvalidOutput | JsonException $error) {
        echo "{$label}: rejected ({$error->getMessage()})", PHP_EOL;
    }
}
