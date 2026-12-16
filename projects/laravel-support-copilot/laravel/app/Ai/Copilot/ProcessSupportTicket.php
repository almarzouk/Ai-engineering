<?php

namespace App\Ai\Copilot;

use App\Ai\Rag\AnswerFromKnowledgeBase;
use App\Ai\Support\SupportTicket;
use Illuminate\Contracts\Queue\ShouldBeUnique;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Queue\Attributes\Backoff;
use Illuminate\Queue\Attributes\MaxExceptions;
use Illuminate\Queue\Attributes\Timeout;
use Illuminate\Queue\Attributes\Tries;
use Illuminate\Queue\Attributes\UniqueFor;
use Throwable;

#[Tries(5)]
#[MaxExceptions(3)]
#[Backoff([10, 60])]
#[Timeout(120)]
#[UniqueFor(600)]
class ProcessSupportTicket implements ShouldBeUnique, ShouldQueue
{
    use Queueable;

    public function __construct(public SupportTicket $ticket) {}

    public function uniqueId(): string
    {
        return (string) $this->ticket->id;
    }

    public function handle(TriageTicket $triage, AnswerFromKnowledgeBase $rag, CopilotGuard $guard): void
    {
        $ticket = $this->ticket;

        if (TicketTriage::where('support_ticket_id', $ticket->id)->exists()) {
            return; // an earlier attempt finished: do not call the model again
        }

        if ($guard->overBudget($ticket->user)) {
            $ticket->update(['status' => 'needs_human']); // the budget ran out after the ticket was accepted

            return;
        }

        try {
            $fields = $triage->handle($ticket);
        } catch (InvalidTriage $e) {
            TicketTriage::create([
                'support_ticket_id' => $ticket->id,
                'status' => 'needs_review',
                'review_notes' => ['errors' => $e->errors, 'model_output' => $e->modelOutput],
            ]);
            $ticket->update(['status' => 'needs_human']);

            return;
        }

        $answer = $rag->ask($ticket->user_id, "{$ticket->subject}\n{$ticket->body}");

        TicketTriage::create([
            'support_ticket_id' => $ticket->id,
            'status' => 'triaged',
            ...$fields,
            'draft_answered' => $answer->answered,
            'draft_text' => $answer->text,
            'citations' => $answer->citations->all(),
            'abstain_reason' => $answer->answered ? null : $answer->reason,
        ]);

        if ($answer->answered) {
            $ticket->replies()->firstOrCreate(
                ['idempotency_key' => 'copilot:'.$ticket->id],
                ['source' => 'ai_draft', 'body' => $answer->text],
            );
        }

        $ticket->update(['status' => $answer->answered ? 'draft_ready' : 'needs_human']);
    }

    public function failed(?Throwable $exception): void
    {
        $this->ticket->update(['status' => 'needs_human']);
    }
}
