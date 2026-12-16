<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\SupportAgent;
use App\Ai\Support\DraftTicketReply;
use App\Ai\Support\SupportTicket;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Queue;
use RuntimeException;
use Tests\TestCase;

class DraftTicketReplyTest extends TestCase
{
    use RefreshDatabase;

    private function ticket(): SupportTicket
    {
        return SupportTicket::create([
            'user_id' => User::factory()->create()->id,
            'subject' => 'Charged twice', 'body' => 'Invoice INV-2041 appears twice on my card.',
        ]);
    }

    public function test_a_ticket_is_drafted_once_even_when_dispatched_twice(): void
    {
        Queue::fake();
        $ticket = $this->ticket();

        DraftTicketReply::dispatch($ticket);
        DraftTicketReply::dispatch($ticket);

        Queue::assertPushedTimes(DraftTicketReply::class, 1);
    }

    public function test_a_retry_does_not_call_the_model_or_save_a_second_draft(): void
    {
        SupportAgent::fake(['We are refunding the duplicate charge.', 'A second draft'])->preventStrayPrompts();
        $ticket = $this->ticket();

        (new DraftTicketReply($ticket))->withFakeQueueInteractions()->handle();
        (new DraftTicketReply($ticket))->withFakeQueueInteractions()->handle(); // the retry

        $this->assertSame(['We are refunding the duplicate charge.'], $ticket->replies()->pluck('body')->all());
        $this->assertSame('draft_ready', $ticket->fresh()->status);
        SupportAgent::assertPromptedTimes(1);
    }

    public function test_the_ticket_goes_to_a_human_when_all_attempts_fail(): void
    {
        $ticket = $this->ticket();

        (new DraftTicketReply($ticket))->failed(new RuntimeException('Provider unavailable'));

        $this->assertSame('needs_human', $ticket->fresh()->status);
        $this->assertSame(0, $ticket->replies()->count());
    }
}
