<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('ticket_triages', function (Blueprint $table) {
            $table->id();
            $table->foreignId('support_ticket_id')->unique()->constrained()->cascadeOnDelete(); // one triage per ticket
            $table->string('status'); // triaged | needs_review
            $table->string('category')->nullable();
            $table->string('urgency')->nullable();
            $table->string('order_reference')->nullable();
            $table->boolean('draft_answered')->default(false);
            $table->text('draft_text')->nullable();
            $table->json('citations')->nullable();
            $table->string('abstain_reason')->nullable();
            $table->json('review_notes')->nullable(); // errors and the raw model output, for the reviewer only
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('ticket_triages');
    }
};
