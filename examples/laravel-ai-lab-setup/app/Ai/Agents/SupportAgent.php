<?php

namespace App\Ai\Agents;

use Laravel\Ai\Attributes\MaxTokens;
use Laravel\Ai\Attributes\Timeout;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Promptable;

#[MaxTokens(300)]
#[Timeout(30)]
class SupportAgent implements Agent
{
    use Promptable;

    public function instructions(): string
    {
        return 'You answer customer questions for an invoicing app. '
            .'Reply in at most two sentences. If you are not sure, say that a human agent will follow up.';
    }

    // The SDK calls these methods when they exist. Both read configuration, so no model name lives in code.
    public function provider(): ?string
    {
        return config('ai-lab.provider');
    }

    public function model(): ?string
    {
        return config('ai-lab.model');
    }
}
