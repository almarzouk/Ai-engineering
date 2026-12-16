<?php

namespace App\Ai\Support;

use App\Ai\Agents\TicketDeskAgent;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Laravel\Ai\Contracts\ConversationStore;

class DeskMessageController
{
    public function __invoke(Request $request, ConversationStore $store): JsonResponse
    {
        $input = $request->validate([
            'message' => ['required', 'string', 'max:2000'],
            'conversation_id' => ['nullable', 'string'],
        ]);
        $user = $request->user();
        $agent = new TicketDeskAgent($user);

        if (isset($input['conversation_id'])) {
            // continue() does not check ownership: the application must, before any history is loaded.
            abort_unless($store->conversationBelongsTo($input['conversation_id'], $user->getMorphClass(), $user->getKey()), 403);
            $agent->continue($input['conversation_id'], as: $user);
        } else {
            $agent->forUser($user);
        }

        $response = $agent->prompt($input['message']);

        return response()->json(['conversation_id' => $response->conversationId, 'answer' => $response->text]);
    }
}
