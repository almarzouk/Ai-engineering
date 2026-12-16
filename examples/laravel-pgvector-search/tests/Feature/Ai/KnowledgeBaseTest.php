<?php

namespace Tests\Feature\Ai;

use App\Ai\Search\KnowledgeBase;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Laravel\Ai\Embeddings;
use Laravel\Ai\Prompts\EmbeddingsPrompt;
use Tests\TestCase;

class KnowledgeBaseTest extends TestCase
{
    use RefreshDatabase;

    // A fake embedding model with three dimensions: how much a text is about refunds, shipping and invoices.
    public static function vector(string $text): array
    {
        $text = strtolower($text);

        return [substr_count($text, 'refund'), substr_count($text, 'ship'), substr_count($text, 'invoice')];
    }

    protected function setUp(): void
    {
        parent::setUp();
        Embeddings::fake(fn (EmbeddingsPrompt $prompt) => array_map(self::vector(...), $prompt->inputs))
            ->preventStrayEmbeddings();
    }

    public function test_search_ranks_the_owners_passages_by_similarity(): void
    {
        [$alice, $bob] = User::factory()->count(2)->create();
        $kb = new KnowledgeBase;
        $kb->add($alice->id, 'Refund policy', 'A refund reaches your card in 5 days. Refund requests need the invoice.');
        $kb->add($alice->id, 'Shipping times', 'We ship within 2 days.');
        $kb->add($alice->id, 'Invoice copies', 'Download any invoice from your account.');
        $kb->add($bob->id, 'Bob refunds', 'Refund refund refund.');

        $results = $kb->search($alice->id, 'When will my refund arrive?');

        $this->assertSame(['Refund policy'], $results->pluck('title')->all()); // Bob's passage never appears
        $this->assertEqualsWithDelta(0.894, $results->first()->similarity, 0.001);
        Embeddings::assertGenerated(fn (EmbeddingsPrompt $prompt) => $prompt->contains('my refund'));
    }

    public function test_a_query_with_no_close_passage_returns_nothing(): void
    {
        $owner = User::factory()->create();
        (new KnowledgeBase)->add($owner->id, 'Shipping times', 'We ship within 2 days.');

        $this->assertCount(0, (new KnowledgeBase)->search($owner->id, 'Is my invoice paid?'));
    }

    public function test_the_postgres_query_filters_by_owner_and_cosine_distance(): void
    {
        $query = (new KnowledgeBase)->pgvectorQuery(7, [0.1, 0.2], limit: 3, minSimilarity: 0.5, connection: 'pgsql');

        $this->assertSame('select *, ("embedding" <=> ?) as "distance" from "knowledge_passages" where "user_id" = ? '
            .'and ("embedding" <=> ?) <= ? order by ("embedding" <=> ?) asc limit 3', $query->toSql());
        $this->assertSame(['[0.1,0.2]', 7, '[0.1,0.2]', 0.5, '[0.1,0.2]'], $query->getBindings());
    }
}
