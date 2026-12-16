<?php

namespace App\Ai\Agents;

use App\Ai\Middleware\MeterTokenUsage;
use App\Models\User;
use Laravel\Ai\Attributes\MaxTokens;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Contracts\HasMiddleware;
use Laravel\Ai\Promptable;

#[MaxTokens(300)]
class GuardedSupportAgent implements Agent, HasMiddleware
{
    use Promptable;

    public function __construct(private User $customer) {}

    public function instructions(): string
    {
        return 'You are a support assistant for an invoicing product. Answer in at most three sentences.';
    }

    public function middleware(): array
    {
        return [new MeterTokenUsage($this->customer)];
    }

    public function provider(): ?string
    {
        return config('ai-lab.provider');
    }

    public function model(): ?string
    {
        return config('ai-lab.model');
    }
}
