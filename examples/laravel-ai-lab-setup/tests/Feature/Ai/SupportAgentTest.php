<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\SupportAgent;
use Laravel\Ai\Prompts\AgentPrompt;
use Tests\TestCase;

class SupportAgentTest extends TestCase
{
    public function test_the_agent_uses_the_configured_provider_and_model(): void
    {
        config(['ai-lab.provider' => 'ollama', 'ai-lab.model' => 'lab-model']);
        SupportAgent::fake(['Refunds reach your card within 5 business days.'])->preventStrayPrompts();

        $response = (new SupportAgent)->prompt('When will my refund arrive?');

        $this->assertSame('Refunds reach your card within 5 business days.', $response->text);
        $this->assertSame('ollama', $response->meta->provider);
        $this->assertSame('lab-model', $response->meta->model);
        SupportAgent::assertPrompted(fn (AgentPrompt $prompt) => $prompt->contains('refund'));
    }

    public function test_the_command_prints_the_answer(): void
    {
        SupportAgent::fake(['Invoice A-17 was paid on 3 March.'])->preventStrayPrompts();

        $this->artisan('support:ask', ['question' => 'Is invoice A-17 paid?'])
            ->expectsOutput('answer: Invoice A-17 was paid on 3 March.')
            ->assertSuccessful();

        SupportAgent::assertPromptedTimes(1);
    }
}
