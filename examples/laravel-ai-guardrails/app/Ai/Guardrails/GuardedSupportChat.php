<?php

namespace App\Ai\Guardrails;

use App\Ai\Agents\GuardedSupportAgent;
use App\Ai\Middleware\MeterTokenUsage;
use App\Models\User;
use Illuminate\Http\Exceptions\ThrottleRequestsException;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\Facades\Validator;

class GuardedSupportChat
{
    public const MAX_MESSAGE_LENGTH = 1000;  // example values: set them from your own traffic and costs
    public const MESSAGES_PER_MINUTE = 5;
    public const DAILY_TOKEN_BUDGET = 20000;

    public function ask(User $user, string $message): string
    {
        Validator::make(['message' => $message], [
            'message' => ['required', 'string', 'max:'.self::MAX_MESSAGE_LENGTH],
        ])->validate(); // 422 before any cost

        $key = "support-chat:{$user->id}";
        if (RateLimiter::tooManyAttempts($key, self::MESSAGES_PER_MINUTE)) {
            throw new ThrottleRequestsException('Too many messages. Try again in '.RateLimiter::availableIn($key).' seconds.');
        }
        RateLimiter::hit($key, 60);

        $budget = config('ai-lab.daily_token_budget', self::DAILY_TOKEN_BUDGET);
        if (MeterTokenUsage::usedToday($user) >= $budget) {
            Log::warning('ai.budget_exceeded', ['user_id' => $user->id]); // an id, never the message or email
            throw new ThrottleRequestsException('Daily AI budget reached. A support agent will reply instead.');
        }

        $response = (new GuardedSupportAgent($user))->prompt($message);

        Log::info('ai.answered', [
            'user_id' => $user->id,
            'model' => $response->meta->model,
            'tokens' => $response->usage->inputTokens + $response->usage->outputTokens,
        ]);

        return $response->text;
    }
}
