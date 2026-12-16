<?php

namespace App\Ai\Support;

use App\Ai\Agents\SupportAgent;
use Illuminate\Http\Request;
use Laravel\Ai\Responses\StreamableAgentResponse;
use Laravel\Ai\Responses\StreamedAgentResponse;
use Throwable;

class StreamTicketAnswer
{
    public function __invoke(Request $request, SupportTicket $ticket): StreamableAgentResponse
    {
        abort_unless($ticket->user()->is($request->user()), 403);

        $prompt = "Answer this support ticket.\nSubject: {$ticket->subject}\n\n{$ticket->body}";

        return (new SupportAgent)
            ->stream($prompt)
            ->then(function (StreamedAgentResponse $response) use ($ticket): void {
                // Runs only after the last event was sent: a cut or failed stream saves nothing.
                $ticket->replies()->create(['source' => 'ai_stream', 'body' => $response->text]);
            })
            ->catch(function (Throwable $e) use ($ticket): void {
                logger()->warning('Ticket answer stream failed', ['ticket' => $ticket->id, 'error' => $e::class]);
            });
    }
}
