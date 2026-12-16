<?php

namespace App\Ai\Copilot;

use RuntimeException;

class InvalidTriage extends RuntimeException
{
    /** @param list<string> $errors @param array<string, mixed> $modelOutput */
    public function __construct(public readonly array $errors, public readonly array $modelOutput)
    {
        parent::__construct('The model returned a triage that failed validation.');
    }
}
