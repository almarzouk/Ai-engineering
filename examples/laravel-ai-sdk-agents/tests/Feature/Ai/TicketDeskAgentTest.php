<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\TicketDeskAgent;
use App\Ai\Support\SupportTicket;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Laravel\Ai\Responses\Data\ToolCall;
use Tests\TestCase;

class TicketDeskAgentTest extends TestCase
{
    use RefreshDatabase;

    public function test_the_agent_runs_the_tool_and_remembers_the_conversation(): void
    {
        $alice = User::factory()->create();
        $ticket = SupportTicket::create(['user_id' => $alice->id, 'subject' => 'Refund', 'body' => 'Where is it?', 'status' => 'draft_ready']);
        TicketDeskAgent::fake([
            new ToolCall('call_1', 'LookUpTicket', ['ticket_id' => $ticket->id]), // step 1: the model asks for the tool
            'Your ticket has a reply waiting for review.',                       // step 2: it answers from the result
            'You are welcome.',
        ])->preventStrayPrompts();

        $response = (new TicketDeskAgent($alice))->forUser($alice)->prompt("Status of ticket {$ticket->id}?");

        $this->assertSame('LookUpTicket', $response->toolResults->first()->name);
        $this->assertStringContainsString('"status":"draft_ready"', $response->toolResults->first()->result);

        $this->actingAs($alice)->postJson(route('ai.desk.messages'), [
            'message' => 'Thanks!', 'conversation_id' => $response->conversationId,
        ])->assertOk()->assertJsonPath('answer', 'You are welcome.');
        $this->assertDatabaseCount('agent_conversation_messages', 4); // two turns: user and assistant each
    }

    public function test_another_user_cannot_continue_the_conversation(): void
    {
        [$alice, $mallory] = User::factory()->count(2)->create();
        TicketDeskAgent::fake(['Hello Alice.'])->preventStrayPrompts();
        $conversationId = $this->actingAs($alice)
            ->postJson(route('ai.desk.messages'), ['message' => 'Hi'])->json('conversation_id');

        $this->actingAs($mallory)->postJson(route('ai.desk.messages'), [
            'message' => 'What did Alice ask?', 'conversation_id' => $conversationId,
        ])->assertForbidden();

        TicketDeskAgent::assertPromptedTimes(1);
    }
}
