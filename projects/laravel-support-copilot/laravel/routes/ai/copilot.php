<?php

use App\Ai\Copilot\CopilotTicketController;
use Illuminate\Support\Facades\Route;

Route::middleware('auth')->prefix('ai/copilot/tickets')->group(function () {
    Route::post('/', [CopilotTicketController::class, 'store'])->name('ai.copilot.tickets.store');
    Route::get('/{ticket}', [CopilotTicketController::class, 'show'])->name('ai.copilot.tickets.show');
});
