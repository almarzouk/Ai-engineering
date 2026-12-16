<?php

namespace App\Ai\Copilot;

use App\Ai\Support\SupportTicket;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class CopilotTicketController
{
    public function store(Request $request, CopilotGuard $guard): JsonResponse
    {
        $input = $request->validate(CopilotGuard::rules()); // 422 before any cost
        $guard->admit($request->user()); // 429 before any cost

        $ticket = SupportTicket::create(['user_id' => $request->user()->id, ...$input]);
        ProcessSupportTicket::dispatch($ticket);

        return response()->json(['id' => $ticket->id, 'status' => $ticket->status], 202);
    }

    public function show(Request $request, SupportTicket $ticket): JsonResponse
    {
        abort_unless($ticket->user()->is($request->user()), 403);

        $triage = TicketTriage::where('support_ticket_id', $ticket->id)->first();

        return response()->json([
            'id' => $ticket->id,
            'subject' => $ticket->subject,
            'status' => $ticket->status,
            'triage' => $triage?->category === null ? null : [
                'category' => $triage->category,
                'urgency' => $triage->urgency,
                'order_reference' => $triage->order_reference,
            ],
            'draft' => $triage?->status === 'triaged' ? [
                'answered' => $triage->draft_answered,
                'text' => $triage->draft_text,
                'sources' => $triage->citations,
                'abstain_reason' => $triage->abstain_reason,
            ] : null,
        ]);
    }
}
