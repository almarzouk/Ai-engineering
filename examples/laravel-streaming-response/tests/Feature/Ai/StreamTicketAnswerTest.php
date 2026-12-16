<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\SupportAgent;
use App\Ai\Support\SupportTicket;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class StreamTicketAnswerTest extends TestCase
{
    use RefreshDatabase;

    private function ticket(User $owner): SupportTicket
    {
        return SupportTicket::create(['user_id' => $owner->id, 'subject' => 'Refund', 'body' => 'Where is my refund?']);
    }

    public function test_the_owner_receives_events_and_the_final_text_is_saved(): void
    {
        SupportAgent::fake(['Your refund was sent today.'])->preventStrayPrompts();
        $owner = User::factory()->create();
        $ticket = $this->ticket($owner);
        $this->actingAs($owner)->get(route('ai.tickets.answer', $ticket))->assertOk()->assertSee('TextDecoderStream');

        $response = $this->actingAs($owner)->post(route('ai.tickets.answer-stream', $ticket));

        $response->assertOk()->assertHeader('X-Accel-Buffering', 'no');
        $body = $response->streamedContent();
        $this->assertStringContainsString('"type":"text_delta","message_id"', $body);
        $this->assertStringEndsWith("data: [DONE]\n\n", $body);
        $this->assertSame('Your refund was sent today.', $ticket->replies()->value('body'));
    }

    public function test_another_user_cannot_stream_the_ticket(): void
    {
        SupportAgent::fake()->preventStrayPrompts();
        $ticket = $this->ticket(User::factory()->create());

        $this->actingAs(User::factory()->create())
            ->post(route('ai.tickets.answer-stream', $ticket))
            ->assertForbidden();

        SupportAgent::assertNeverPrompted();
    }

    public function test_guests_and_floods_are_rejected(): void
    {
        SupportAgent::fake(fn () => 'ok');
        $owner = User::factory()->create();
        $ticket = $this->ticket($owner);

        $this->postJson(route('ai.tickets.answer-stream', $ticket))->assertUnauthorized();

        for ($i = 0; $i < 6; $i++) {
            $this->actingAs($owner)->post(route('ai.tickets.answer-stream', $ticket))->assertOk();
        }
        $this->actingAs($owner)->post(route('ai.tickets.answer-stream', $ticket))->assertTooManyRequests();
    }
}
