<?php

namespace App\Ai\Invoices;

use Illuminate\Database\Eloquent\Model;

class ExtractedInvoice extends Model
{
    protected $guarded = ['id'];

    protected function casts(): array
    {
        return [
            'subtotal' => 'decimal:2',
            'tax' => 'decimal:2',
            'total' => 'decimal:2',
            'issued_on' => 'date',
            'review_notes' => 'array',
        ];
    }
}
