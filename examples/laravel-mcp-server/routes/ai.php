<?php

use App\Mcp\Servers\SupportDeskServer;
use Laravel\Mcp\Facades\Mcp;

// laravel/mcp loads this file by itself, without the web middleware group.
Mcp::web('/mcp/support', SupportDeskServer::class)
    ->middleware(['auth', 'throttle:60,1']) // in production use a token guard such as auth:sanctum
    ->name('mcp.support');

Mcp::local('support-desk', SupportDeskServer::class); // stdio: php artisan mcp:start support-desk
