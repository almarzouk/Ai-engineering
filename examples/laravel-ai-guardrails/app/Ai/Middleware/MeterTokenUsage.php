<?php

namespace App\Ai\Middleware;

use App\Models\User;
use Closure;
use Illuminate\Support\Facades\DB;
use Laravel\Ai\Gateway\StepResponse;
use Laravel\Ai\PendingStep;

class MeterTokenUsage
{
    public function __construct(private User $user) {}

    public function handle(PendingStep $step, Closure $next)
    {
        // Runs once per step, after the provider answered, so tool loops are counted too.
        return $next($step)->then(fn (StepResponse $response) => self::record(
            $this->user, $response->usage->inputTokens, $response->usage->outputTokens,
        ));
    }

    public static function record(User $user, int $inputTokens, int $outputTokens): void
    {
        $day = ['user_id' => $user->id, 'day' => today()->toDateString()];

        DB::table('ai_token_usages')->insertOrIgnore($day);
        DB::table('ai_token_usages')->where($day)
            ->incrementEach(['input_tokens' => $inputTokens, 'output_tokens' => $outputTokens]);
    }

    public static function usedToday(User $user): int
    {
        $row = DB::table('ai_token_usages')->where(['user_id' => $user->id, 'day' => today()->toDateString()])->first();

        return $row ? $row->input_tokens + $row->output_tokens : 0;
    }
}
