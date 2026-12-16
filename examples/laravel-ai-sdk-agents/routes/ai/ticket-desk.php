<?php

use App\Ai\Support\DeskMessageController;
use Illuminate\Support\Facades\Route;

Route::post('/ai/desk/messages', DeskMessageController::class)
    ->middleware(['auth', 'throttle:20,1']) // example value: 20 messages per minute for each user
    ->name('ai.desk.messages');
