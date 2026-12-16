<?php

namespace App\Mcp\Servers;

use App\Mcp\Tools\GetTicketStatus;
use Laravel\Mcp\Server;
use Laravel\Mcp\Server\Attributes\Instructions;
use Laravel\Mcp\Server\Attributes\Name;
use Laravel\Mcp\Server\Attributes\Version;

#[Name('Support Desk')]
#[Version('1.0.0')]
#[Instructions('Read the signed-in customer\'s support tickets. This server cannot change anything.')]
class SupportDeskServer extends Server
{
    protected array $tools = [
        GetTicketStatus::class,
    ];

    protected array $resources = [];

    protected array $prompts = [];
}
