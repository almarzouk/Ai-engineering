<?php

namespace App\Ai\Search;

use Illuminate\Database\Eloquent\Builder;
use Illuminate\Support\Collection;
use Laravel\Ai\Embeddings;

class KnowledgeBase
{
    public function add(int $ownerId, string $title, string $content): KnowledgePassage
    {
        return KnowledgePassage::create([
            'user_id' => $ownerId,
            'title' => $title,
            'content' => $content,
            'embedding' => $this->embed($content),
        ]);
    }

    /** @return Collection<int, KnowledgePassage> best match first, each with a "similarity" attribute */
    public function search(int $ownerId, string $query, int $limit = 3, float $minSimilarity = 0.5): Collection
    {
        $vector = $this->embed($query);

        if ((new KnowledgePassage)->getConnection()->getDriverName() === 'pgsql') {
            return $this->pgvectorQuery($ownerId, $vector, $limit, $minSimilarity)->get()
                ->each(fn (KnowledgePassage $passage) => $passage->similarity = 1 - $passage->distance);
        }

        return KnowledgePassage::where('user_id', $ownerId)->get() // SQLite: compare in PHP, fine for small sets
            ->each(fn (KnowledgePassage $passage) => $passage->similarity = self::cosine($vector, $passage->embedding))
            ->filter(fn (KnowledgePassage $passage) => $passage->similarity >= $minSimilarity)
            ->sortByDesc('similarity')
            ->take($limit)
            ->values();
    }

    public function pgvectorQuery(int $ownerId, array $vector, int $limit, float $minSimilarity, ?string $connection = null): Builder
    {
        return KnowledgePassage::on($connection)
            ->select('*')
            ->selectVectorDistance('embedding', $vector, as: 'distance')
            ->where('user_id', $ownerId) // the owner filter is part of the query, never applied afterwards
            ->whereVectorSimilarTo('embedding', $vector, minSimilarity: $minSimilarity)
            ->limit($limit);
    }

    public static function cosine(array $a, array $b): float
    {
        $dot = $normA = $normB = 0.0;
        foreach ($a as $i => $value) {
            $dot += $value * $b[$i];
            $normA += $value ** 2;
            $normB += $b[$i] ** 2;
        }

        return $normA && $normB ? $dot / (sqrt($normA) * sqrt($normB)) : 0.0;
    }

    private function embed(string $text): array
    {
        return Embeddings::for([$text])
            ->dimensions(config('ai-lab.embeddings.dimensions'))
            ->generate(config('ai-lab.embeddings.provider'), config('ai-lab.embeddings.model'))
            ->embeddings[0];
    }
}
