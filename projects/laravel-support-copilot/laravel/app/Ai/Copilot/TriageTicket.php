<?php

namespace App\Ai\Copilot;

use App\Ai\Agents\TicketTriageAgent;
use App\Ai\Support\SupportTicket;
use Illuminate\Support\Facades\Validator;

class TriageTicket
{
    public const CATEGORIES = ['billing', 'refund', 'shipping', 'technical', 'other'];

    public const URGENCIES = ['low', 'normal', 'high'];

    /** @return array{category: string, urgency: string, order_reference: ?string} */
    public function handle(SupportTicket $ticket): array
    {
        $fields = (new TicketTriageAgent($ticket->user))
            ->prompt("<ticket>\nSubject: {$ticket->subject}\n\n{$ticket->body}\n</ticket>")
            ->toArray(); // an answer the SDK cannot decode arrives as []

        if (($fields['order_reference'] ?? null) === '') {
            $fields['order_reference'] = null; // the model says "no order" with an empty string
        }

        $validator = Validator::make($fields, [
            'category' => ['required', 'in:'.implode(',', self::CATEGORIES)],
            'urgency' => ['required', 'in:'.implode(',', self::URGENCIES)],
            'order_reference' => ['nullable', 'string', 'regex:/^ORD-\d{3,8}$/'],
        ]);

        if ($validator->fails()) {
            throw new InvalidTriage($validator->errors()->all(), $fields);
        }

        return $validator->validated() + ['order_reference' => null];
    }
}
