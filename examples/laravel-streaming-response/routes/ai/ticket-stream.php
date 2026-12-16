<?php

use App\Ai\Support\StreamTicketAnswer;
use App\Ai\Support\SupportTicket;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::middleware('auth')->prefix('ai/tickets/{ticket}')->group(function () {
    Route::get('/answer', function (Request $request, SupportTicket $ticket) {
        abort_unless($ticket->user()->is($request->user()), 403);

        return view('ai.ticket-answer', ['ticket' => $ticket]);
    })->name('ai.tickets.answer');

    Route::post('/answer-stream', StreamTicketAnswer::class)
        ->middleware('throttle:6,1') // example value: 6 streams per minute for each user
        ->name('ai.tickets.answer-stream');
});
