<?php

namespace Tests\Feature\Ai;

use App\Ai\Support\SupportTicket;
use App\Mcp\Servers\SupportDeskServer;
use App\Mcp\Tools\GetTicketStatus;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class SupportDeskServerTest extends TestCase
{
    use RefreshDatabase;

    public function test_a_customer_reads_only_their_own_ticket(): void
    {
        [$alice, $bob] = User::factory()->count(2)->create();
        $ticket = SupportTicket::create(['user_id' => $alice->id, 'subject' => 'Refund', 'body' => 'Where is it?']);

        SupportDeskServer::actingAs($alice)->tool(GetTicketStatus::class, ['ticket_id' => $ticket->id])
            ->assertOk()
            ->assertStructuredContentPaths(['subject' => 'Refund', 'status' => 'open']);

        SupportDeskServer::actingAs($bob)->tool(GetTicketStatus::class, ['ticket_id' => $ticket->id])
            ->assertHasErrors(["Ticket {$ticket->id} was not found."]);
    }

    public function test_invalid_arguments_and_missing_user_are_errors(): void
    {
        SupportDeskServer::tool(GetTicketStatus::class, ['ticket_id' => 1]) // no user, as on a local server
            ->assertHasErrors(['Sign in to read ticket status.']);

        SupportDeskServer::actingAs(User::factory()->create())->tool(GetTicketStatus::class, ['ticket_id' => 'abc'])
            ->assertHasErrors(['ticket_id must be a ticket number such as 42.']);
    }

    public function test_the_web_transport_requires_authentication(): void
    {
        $call = ['jsonrpc' => '2.0', 'id' => 1, 'method' => 'tools/list'];

        $this->postJson(route('mcp.support'), $call)->assertUnauthorized();

        $this->actingAs(User::factory()->create())->postJson(route('mcp.support'), $call)
            ->assertOk()
            ->assertJsonPath('result.tools.0.name', 'get-ticket-status')
            ->assertJsonPath('result.tools.0.annotations.readOnlyHint', true);
    }
}
