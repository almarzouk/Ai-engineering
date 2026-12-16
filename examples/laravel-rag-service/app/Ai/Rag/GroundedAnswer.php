<?php

namespace App\Ai\Rag;

use Illuminate\Support\Collection;

final readonly class GroundedAnswer
{
    /** @param Collection<int, array{id: int, title: string}> $citations */
    public function __construct(
        public bool $answered,
        public string $text,
        public Collection $citations,
        public string $reason = '',
    ) {}

    public static function abstain(string $reason): self
    {
        return new self(false, "I could not find this in our help articles. A support agent will reply.", collect(), $reason);
    }
}
