<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\GroundedAnswerAgent;
use App\Ai\Agents\TicketTriageAgent;
use App\Ai\Copilot\CopilotGuard;
use App\Ai\Copilot\ProcessSupportTicket;
use App\Ai\Middleware\MeterTokenUsage;
use App\Ai\Search\KnowledgeBase;
use App\Ai\Support\SupportTicket;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Queue;
use Laravel\Ai\Embeddings;
use Laravel\Ai\Prompts\EmbeddingsPrompt;
use Laravel\Ai\Responses\Data\Meta;
use Laravel\Ai\Responses\Data\TextUsage;
use Laravel\Ai\Responses\StructuredTextResponse;
use RuntimeException;
use Tests\TestCase;

class SupportCopilotTest extends TestCase
{
    use RefreshDatabase;

    private User $customer;

    private int $refundPolicy;

    protected function setUp(): void
    {
        parent::setUp();
        Embeddings::fake(fn (EmbeddingsPrompt $prompt) => array_map(KnowledgeBaseTest::vector(...), $prompt->inputs))
            ->preventStrayEmbeddings();
        $this->customer = User::factory()->create();
        $this->refundPolicy = (new KnowledgeBase)
            ->add($this->customer->id, 'Refund policy', 'A refund reaches your card in 5 days.')->id;
    }

    private function triage(array $fields): StructuredTextResponse
    {
        return new StructuredTextResponse($fields, json_encode($fields), new TextUsage(inputTokens: 90, outputTokens: 10), new Meta('fake', 'fake-model'));
    }

    private function submit(string $subject = 'Where is my refund?', string $body = 'Order ORD-1042 was cancelled last week.')
    {
        return $this->actingAs($this->customer)->postJson(route('ai.copilot.tickets.store'), compact('subject', 'body'));
    }

    public function test_a_ticket_is_triaged_and_drafted_with_its_sources(): void
    {
        TicketTriageAgent::fake([$this->triage(['category' => 'refund', 'urgency' => 'high', 'order_reference' => 'ORD-1042'])])->preventStrayPrompts();
        GroundedAnswerAgent::fake([['answer' => 'Your refund reaches your card in 5 days.', 'sources' => [$this->refundPolicy]]])->preventStrayPrompts();

        $id = $this->submit()->assertStatus(202)->json('id'); // the queue is "sync" in tests, so the job already ran

        $this->actingAs($this->customer)->getJson(route('ai.copilot.tickets.show', $id))
            ->assertOk()
            ->assertJsonPath('status', 'draft_ready')
            ->assertJsonPath('triage', ['category' => 'refund', 'urgency' => 'high', 'order_reference' => 'ORD-1042'])
            ->assertJsonPath('draft.answered', true)
            ->assertJsonPath('draft.text', 'Your refund reaches your card in 5 days.')
            ->assertJsonPath('draft.sources', [['id' => $this->refundPolicy, 'title' => 'Refund policy']]);
        $this->assertDatabaseHas('ticket_replies', ['support_ticket_id' => $id, 'source' => 'ai_draft']);
        $this->assertSame(100, MeterTokenUsage::usedToday($this->customer)); // the triage step was metered
        TicketTriageAgent::assertPrompted(fn ($prompt) => $prompt->contains('<ticket>') && $prompt->contains('ORD-1042'));
    }

    public function test_invalid_model_output_sends_the_ticket_to_a_human_without_a_draft(): void
    {
        TicketTriageAgent::fake([['category' => 'complaint', 'urgency' => 'high', 'order_reference' => 'my order']])->preventStrayPrompts();
        GroundedAnswerAgent::fake()->preventStrayPrompts();

        $id = $this->submit()->assertStatus(202)->json('id');

        $this->actingAs($this->customer)->getJson(route('ai.copilot.tickets.show', $id))
            ->assertOk()->assertJsonPath('status', 'needs_human')->assertJsonPath('triage', null)->assertJsonPath('draft', null);
        $this->assertDatabaseHas('ticket_triages', ['support_ticket_id' => $id, 'status' => 'needs_review']);
        GroundedAnswerAgent::assertNeverPrompted();
    }

    public function test_an_unrelated_ticket_abstains_without_calling_the_answer_model(): void
    {
        TicketTriageAgent::fake([['category' => 'technical', 'urgency' => 'normal', 'order_reference' => '']])->preventStrayPrompts();
        GroundedAnswerAgent::fake()->preventStrayPrompts();

        $id = $this->submit('App crashes', 'The mobile app closes when I sign in.')->json('id');

        $this->actingAs($this->customer)->getJson(route('ai.copilot.tickets.show', $id))
            ->assertOk()
            ->assertJsonPath('status', 'needs_human')
            ->assertJsonPath('triage.order_reference', null)
            ->assertJsonPath('draft.answered', false)
            ->assertJsonPath('draft.sources', [])
            ->assertJsonPath('draft.abstain_reason', 'no_passage_above_threshold');
        GroundedAnswerAgent::assertNeverPrompted();
        $this->assertDatabaseMissing('ticket_replies', ['support_ticket_id' => $id]);
    }

    public function test_a_user_over_budget_is_rejected_before_any_model_call(): void
    {
        config(['ai-lab.daily_token_budget' => 100]);
        MeterTokenUsage::record($this->customer, inputTokens: 80, outputTokens: 20);
        TicketTriageAgent::fake()->preventStrayPrompts();

        $this->submit()->assertStatus(429);

        $this->assertSame(0, SupportTicket::count());
        TicketTriageAgent::assertNeverPrompted();
    }

    public function test_the_budget_is_checked_again_when_the_job_runs(): void
    {
        $ticket = SupportTicket::create(['user_id' => $this->customer->id, 'subject' => 'Refund', 'body' => 'Where is it?']);
        config(['ai-lab.daily_token_budget' => 100]);
        MeterTokenUsage::record($this->customer, inputTokens: 100, outputTokens: 0);
        TicketTriageAgent::fake()->preventStrayPrompts();

        app()->call([new ProcessSupportTicket($ticket), 'handle']);

        $this->assertSame('needs_human', $ticket->fresh()->status);
        TicketTriageAgent::assertNeverPrompted();
    }

    public function test_a_user_cannot_flood_the_endpoint(): void
    {
        Queue::fake();

        for ($i = 0; $i < CopilotGuard::TICKETS_PER_MINUTE; $i++) {
            $this->submit()->assertStatus(202);
        }
        $this->submit()->assertStatus(429);

        Queue::assertPushedTimes(ProcessSupportTicket::class, CopilotGuard::TICKETS_PER_MINUTE);
    }

    public function test_invalid_input_is_rejected_with_422(): void
    {
        Queue::fake();

        $this->submit('', 'Body')->assertUnprocessable()->assertJsonValidationErrors('subject');
        $this->submit('Subject', str_repeat('a', CopilotGuard::MAX_BODY_LENGTH + 1))->assertUnprocessable()->assertJsonValidationErrors('body');

        $this->assertSame(0, SupportTicket::count());
        Queue::assertNothingPushed();
    }

    public function test_only_the_owner_can_read_a_ticket(): void
    {
        $ticket = SupportTicket::create(['user_id' => $this->customer->id, 'subject' => 'Refund', 'body' => 'Where is it?']);

        $this->getJson(route('ai.copilot.tickets.show', $ticket))->assertUnauthorized();
        $this->actingAs(User::factory()->create())->getJson(route('ai.copilot.tickets.show', $ticket))->assertForbidden();
    }

    public function test_a_retry_does_not_triage_the_ticket_twice(): void
    {
        $ticket = SupportTicket::create(['user_id' => $this->customer->id, 'subject' => 'Refund', 'body' => 'Where is my refund?']);
        TicketTriageAgent::fake([['category' => 'refund', 'urgency' => 'low', 'order_reference' => ''], ['category' => 'other', 'urgency' => 'low', 'order_reference' => '']])
            ->preventStrayPrompts();
        GroundedAnswerAgent::fake([['answer' => 'Within 5 days.', 'sources' => [$this->refundPolicy]]])->preventStrayPrompts();

        app()->call([new ProcessSupportTicket($ticket), 'handle']);
        app()->call([new ProcessSupportTicket($ticket), 'handle']); // the retry

        TicketTriageAgent::assertPromptedTimes(1);
        $this->assertDatabaseCount('ticket_triages', 1);
        $this->assertSame(1, $ticket->replies()->count());
    }

    public function test_the_ticket_goes_to_a_human_when_all_attempts_fail(): void
    {
        $ticket = SupportTicket::create(['user_id' => $this->customer->id, 'subject' => 'Refund', 'body' => 'Where is it?']);

        (new ProcessSupportTicket($ticket))->failed(new RuntimeException('Provider unavailable'));

        $this->assertSame('needs_human', $ticket->fresh()->status);
    }
}
