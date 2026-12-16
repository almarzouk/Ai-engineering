<?php

namespace App\Ai\Invoices;

use App\Ai\Agents\InvoiceExtractor;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Validator as ValidatorInstance;

class ExtractInvoice
{
    private const RULES = [
        'number' => ['required', 'string', 'regex:/^INV-\d{3,8}$/'],
        'vendor' => ['required', 'string', 'max:120'],
        'currency' => ['required', 'in:USD,EUR,SAR'],
        'subtotal' => ['required', 'numeric', 'min:0'],
        'tax' => ['required', 'numeric', 'min:0'],
        'total' => ['required', 'numeric', 'gt:0'],
        'issued_on' => ['required', 'date_format:Y-m-d', 'before_or_equal:today'],
    ];

    public function handle(string $documentText): ExtractedInvoice
    {
        $fields = (new InvoiceExtractor)
            ->prompt("<document>\n{$documentText}\n</document>")
            ->toArray(); // an answer the SDK cannot decode arrives as []

        $validator = Validator::make($fields, self::RULES)->after($this->totalsAddUp(...));

        if ($validator->fails()) {
            return ExtractedInvoice::create([
                'source_text' => $documentText,
                'status' => 'needs_review',
                'review_notes' => ['errors' => $validator->errors()->all(), 'model_output' => $fields],
            ]);
        }

        return ExtractedInvoice::create([
            'source_text' => $documentText,
            'status' => 'extracted',
            ...$validator->validated(),
        ]);
    }

    private function totalsAddUp(ValidatorInstance $validator): void
    {
        if ($validator->errors()->hasAny(['subtotal', 'tax', 'total'])) {
            return;
        }

        $data = $validator->getData();

        if (abs($data['subtotal'] + $data['tax'] - $data['total']) > 0.01) {
            $validator->errors()->add('total', 'The total does not equal subtotal plus tax.');
        }
    }
}
