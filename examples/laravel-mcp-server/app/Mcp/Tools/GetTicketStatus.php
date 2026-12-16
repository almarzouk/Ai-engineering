<?php

namespace App\Mcp\Tools;

use App\Ai\Support\SupportTicket;
use Illuminate\Contracts\JsonSchema\JsonSchema;
use Laravel\Mcp\Request;
use Laravel\Mcp\Response;
use Laravel\Mcp\ResponseFactory;
use Laravel\Mcp\Server\Attributes\Description;
use Laravel\Mcp\Server\Tool;
use Laravel\Mcp\Server\Tools\Annotations\IsIdempotent;
use Laravel\Mcp\Server\Tools\Annotations\IsReadOnly;

#[Description('Returns the subject and status of one of the signed-in customer\'s support tickets.')]
#[IsReadOnly]
#[IsIdempotent]
class GetTicketStatus extends Tool
{
    public function handle(Request $request): Response|ResponseFactory
    {
        $user = $request->user();

        if ($user === null) {
            return Response::error('Sign in to read ticket status.'); // a local server has no signed-in user
        }

        $input = $request->validate(
            ['ticket_id' => 'required|integer|min:1'],
            ['ticket_id.integer' => 'ticket_id must be a ticket number such as 42.'],
        );

        $ticket = SupportTicket::where('user_id', $user->id)->find($input['ticket_id']);

        if ($ticket === null) {
            return Response::error("Ticket {$input['ticket_id']} was not found.");
        }

        return Response::structured(['id' => $ticket->id, 'subject' => $ticket->subject, 'status' => $ticket->status]);
    }

    public function schema(JsonSchema $schema): array
    {
        return [
            'ticket_id' => $schema->integer()->min(1)->description('The ticket number.')->required(),
        ];
    }
}
