<?php

namespace App\Ai\Tools;

use App\Ai\Support\SupportTicket;
use App\Models\User;
use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Ai\Contracts\Tool;
use Laravel\Ai\Tools\Request;
use Stringable;

class LookUpTicket implements Tool
{
    public function __construct(private User $customer) {}

    public function description(): Stringable|string
    {
        return 'Look up the status of one of the current customer\'s support tickets by its number.';
    }

    public function handle(Request $request): Stringable|string
    {
        $input = $request->validate(['ticket_id' => 'required|integer|min:1']); // errors go back to the model

        $ticket = SupportTicket::where('user_id', $this->customer->id)->find($input['ticket_id']);

        if ($ticket === null) {
            return "Ticket {$input['ticket_id']} does not exist for this customer.";
        }

        return json_encode(['id' => $ticket->id, 'subject' => $ticket->subject, 'status' => $ticket->status]);
    }

    public function schema(JsonSchema $schema): array
    {
        return [
            'ticket_id' => $schema->integer()->min(1)->required(),
        ];
    }
}
