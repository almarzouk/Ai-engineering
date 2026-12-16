<?php

namespace App\Ai\Copilot;

use App\Ai\Support\SupportTicket;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class TicketTriage extends Model
{
    protected $guarded = ['id'];

    protected function casts(): array
    {
        return [
            'draft_answered' => 'boolean',
            'citations' => 'array',
            'review_notes' => 'array',
        ];
    }

    public function ticket(): BelongsTo
    {
        return $this->belongsTo(SupportTicket::class, 'support_ticket_id');
    }
}
