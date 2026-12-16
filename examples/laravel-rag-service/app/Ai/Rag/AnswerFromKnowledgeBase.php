<?php

namespace App\Ai\Rag;

use App\Ai\Agents\GroundedAnswerAgent;
use App\Ai\Search\KnowledgeBase;
use App\Ai\Search\KnowledgePassage;
use Illuminate\Support\Collection;

class AnswerFromKnowledgeBase
{
    public const MIN_SIMILARITY = 0.5; // example value: tune it on real questions

    public function __construct(private KnowledgeBase $knowledgeBase) {}

    public function ask(int $ownerId, string $question): GroundedAnswer
    {
        $passages = $this->knowledgeBase->search($ownerId, $question, limit: 3, minSimilarity: self::MIN_SIMILARITY);

        if ($passages->isEmpty()) {
            return GroundedAnswer::abstain('no_passage_above_threshold'); // the model is never called
        }

        $response = (new GroundedAnswerAgent)->prompt(
            "<sources>\n{$this->context($passages)}\n</sources>\n\nQuestion: {$question}"
        );

        // Keep only citations that point to passages we actually sent.
        $cited = $passages->whereIn('id', $response['sources'] ?? [])->values();
        $answer = trim($response['answer'] ?? '');

        if ($answer === '' || $cited->isEmpty()) {
            return GroundedAnswer::abstain('model_found_no_supported_answer');
        }

        return new GroundedAnswer(
            answered: true,
            text: $answer,
            citations: $cited->map(fn (KnowledgePassage $passage) => ['id' => $passage->id, 'title' => $passage->title]),
        );
    }

    private function context(Collection $passages): string
    {
        return $passages
            ->map(fn (KnowledgePassage $passage) => "[source {$passage->id}] {$passage->title}\n{$passage->content}")
            ->implode("\n\n");
    }
}
