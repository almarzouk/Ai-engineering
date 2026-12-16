<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('extracted_invoices', function (Blueprint $table) {
            $table->id();
            $table->text('source_text');
            $table->string('status')->index(); // extracted | needs_review
            $table->string('number')->nullable()->unique();
            $table->string('vendor')->nullable();
            $table->char('currency', 3)->nullable();
            $table->decimal('subtotal', 12, 2)->nullable();
            $table->decimal('tax', 12, 2)->nullable();
            $table->decimal('total', 12, 2)->nullable();
            $table->date('issued_on')->nullable();
            $table->json('review_notes')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('extracted_invoices');
    }
};
