<?php

namespace App\Ai\Copilot;

use App\Ai\Guardrails\GuardedSupportChat;
use App\Ai\Middleware\MeterTokenUsage;
use App\Models\User;
use Illuminate\Http\Exceptions\ThrottleRequestsException;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\RateLimiter;

class CopilotGuard
{
    public const MAX_SUBJECT_LENGTH = 120; // example values: set them from your own traffic and costs

    public const MAX_BODY_LENGTH = 2000;

    public const TICKETS_PER_MINUTE = 3;

    public static function rules(): array
    {
        return [
            'subject' => ['required', 'string', 'max:'.self::MAX_SUBJECT_LENGTH],
            'body' => ['required', 'string', 'max:'.self::MAX_BODY_LENGTH],
        ];
    }

    /** Runs before a ticket is stored: the cheapest check first, and no model call on rejection. */
    public function admit(User $user): void
    {
        $key = "copilot-tickets:{$user->id}";
        if (RateLimiter::tooManyAttempts($key, self::TICKETS_PER_MINUTE)) {
            throw new ThrottleRequestsException('Too many tickets. Try again in '.RateLimiter::availableIn($key).' seconds.');
        }
        RateLimiter::hit($key, 60);

        if ($this->overBudget($user)) {
            throw new ThrottleRequestsException('Daily AI budget reached. A support agent will reply instead.');
        }
    }

    public function overBudget(User $user): bool
    {
        $budget = config('ai-lab.daily_token_budget', GuardedSupportChat::DAILY_TOKEN_BUDGET);

        if (MeterTokenUsage::usedToday($user) < $budget) {
            return false;
        }

        Log::warning('ai.budget_exceeded', ['user_id' => $user->id]); // an id, never the ticket text

        return true;
    }
}
