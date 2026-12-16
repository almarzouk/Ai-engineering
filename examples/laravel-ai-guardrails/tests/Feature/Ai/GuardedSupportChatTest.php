<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\GuardedSupportAgent;
use App\Ai\Guardrails\GuardedSupportChat;
use App\Ai\Middleware\MeterTokenUsage;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\Exceptions\ThrottleRequestsException;
use Laravel\Ai\Responses\Data\Meta;
use Laravel\Ai\Responses\Data\TextUsage;
use Laravel\Ai\Responses\TextResponse;
use Tests\TestCase;

class GuardedSupportChatTest extends TestCase
{
    use RefreshDatabase;

    public function test_usage_is_recorded_after_a_successful_call(): void
    {
        $user = User::factory()->create();
        GuardedSupportAgent::fake([
            new TextResponse('Your invoice is paid.', new TextUsage(inputTokens: 120, outputTokens: 30), new Meta('fake', 'fake-model')),
        ])->preventStrayPrompts();

        $answer = app(GuardedSupportChat::class)->ask($user, 'Is invoice A-17 paid?');

        $this->assertSame('Your invoice is paid.', $answer);
        $this->assertDatabaseHas('ai_token_usages', ['user_id' => $user->id, 'input_tokens' => 120, 'output_tokens' => 30]);
        $this->assertSame(150, MeterTokenUsage::usedToday($user));
    }

    public function test_an_exhausted_budget_rejects_before_the_model_is_called(): void
    {
        config(['ai-lab.daily_token_budget' => 100]);
        $user = User::factory()->create();
        MeterTokenUsage::record($user, inputTokens: 80, outputTokens: 20);
        GuardedSupportAgent::fake()->preventStrayPrompts();

        try {
            app(GuardedSupportChat::class)->ask($user, 'Is invoice A-17 paid?');
            $this->fail('The budget guard did not reject the request.');
        } catch (ThrottleRequestsException $e) {
            $this->assertSame(429, $e->getStatusCode());
        }

        GuardedSupportAgent::assertNeverPrompted();
    }
}
