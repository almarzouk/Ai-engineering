<?php

namespace Tests\Feature\Ai;

use App\Ai\Agents\InvoiceExtractor;
use App\Ai\Invoices\ExtractInvoice;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class ExtractInvoiceTest extends TestCase
{
    use RefreshDatabase;

    private const DOCUMENT = "Northwind Supplies\nInvoice INV-2041, 2026-11-30\nSubtotal 100.00 USD, VAT 15.00, Total 115.00";

    public function test_a_valid_extraction_is_saved(): void
    {
        InvoiceExtractor::fake([[
            'number' => 'INV-2041', 'vendor' => 'Northwind Supplies', 'currency' => 'USD',
            'subtotal' => 100, 'tax' => 15, 'total' => 115, 'issued_on' => '2026-11-30',
        ]])->preventStrayPrompts();

        $invoice = (new ExtractInvoice)->handle(self::DOCUMENT);

        $this->assertSame('extracted', $invoice->status);
        $this->assertSame('115.00', $invoice->total);
        $this->assertDatabaseHas('extracted_invoices', ['number' => 'INV-2041', 'status' => 'extracted']);
        InvoiceExtractor::assertPrompted(fn ($prompt) => $prompt->contains('<document>'));
    }

    public function test_an_invalid_extraction_is_held_for_review(): void
    {
        InvoiceExtractor::fake([[
            'number' => 'INV-2041', 'vendor' => 'Northwind Supplies', 'currency' => 'USD',
            'subtotal' => 100, 'tax' => 15, 'total' => 150, 'issued_on' => '2099-01-01',
        ]])->preventStrayPrompts();

        $invoice = (new ExtractInvoice)->handle(self::DOCUMENT);

        $this->assertSame('needs_review', $invoice->status);
        $this->assertNull($invoice->total);
        $this->assertCount(2, $invoice->review_notes['errors']);
        $this->assertDatabaseMissing('extracted_invoices', ['number' => 'INV-2041']);
    }
}
