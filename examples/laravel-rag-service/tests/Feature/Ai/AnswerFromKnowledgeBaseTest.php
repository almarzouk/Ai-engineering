<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\GroundedAnswerAgent;
use App\Ai\Rag\AnswerFromKnowledgeBase;
use App\Ai\Search\KnowledgeBase;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Laravel\Ai\Embeddings;
use Laravel\Ai\Prompts\AgentPrompt;
use Laravel\Ai\Prompts\EmbeddingsPrompt;
use Tests\TestCase;

class AnswerFromKnowledgeBaseTest extends TestCase
{
    use RefreshDatabase;

    private int $owner;

    private int $refundPolicy;

    protected function setUp(): void
    {
        parent::setUp();
        Embeddings::fake(fn (EmbeddingsPrompt $prompt) => array_map(KnowledgeBaseTest::vector(...), $prompt->inputs));
        $this->owner = User::factory()->create()->id;
        $kb = new KnowledgeBase;
        $this->refundPolicy = $kb->add($this->owner, 'Refund policy', 'A refund reaches your card in 5 days.')->id;
        $kb->add($this->owner, 'Shipping times', 'We ship within 2 days.');
    }

    public function test_a_grounded_answer_cites_the_retrieved_passage(): void
    {
        GroundedAnswerAgent::fake([['answer' => 'Your refund reaches your card in 5 days.', 'sources' => [$this->refundPolicy]]])
            ->preventStrayPrompts();

        $answer = app(AnswerFromKnowledgeBase::class)->ask($this->owner, 'When does my refund arrive?');

        $this->assertTrue($answer->answered);
        $this->assertSame([['id' => $this->refundPolicy, 'title' => 'Refund policy']], $answer->citations->all());
        GroundedAnswerAgent::assertPrompted(fn (AgentPrompt $prompt) => $prompt->contains("[source {$this->refundPolicy}] Refund policy")
            && ! $prompt->contains('We ship within 2 days.'));
    }

    public function test_it_abstains_without_calling_the_model_when_nothing_is_retrieved(): void
    {
        GroundedAnswerAgent::fake()->preventStrayPrompts();

        $answer = app(AnswerFromKnowledgeBase::class)->ask($this->owner, 'Can I pay my invoice in cash?');

        $this->assertFalse($answer->answered);
        $this->assertSame('no_passage_above_threshold', $answer->reason);
        GroundedAnswerAgent::assertNeverPrompted();
    }

    public function test_a_citation_to_a_passage_that_was_not_sent_is_rejected(): void
    {
        GroundedAnswerAgent::fake([['answer' => 'Refunds take 1 day.', 'sources' => [999]]])->preventStrayPrompts();

        $answer = app(AnswerFromKnowledgeBase::class)->ask($this->owner, 'When does my refund arrive?');

        $this->assertFalse($answer->answered);
        $this->assertSame('model_found_no_supported_answer', $answer->reason);
    }
}
