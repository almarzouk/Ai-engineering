<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        $pgsql = Schema::getConnection()->getDriverName() === 'pgsql';

        if ($pgsql) {
            Schema::ensureVectorExtensionExists();
        }

        Schema::create('knowledge_passages', function (Blueprint $table) use ($pgsql) {
            $table->id();
            $table->foreignId('user_id')->constrained()->cascadeOnDelete(); // the owner: every search is scoped to it
            $table->string('title');
            $table->text('content');
            $pgsql
                ? $table->vector('embedding', dimensions: config('ai-lab.embeddings.dimensions'))->index() // HNSW, cosine
                : $table->json('embedding'); // SQLite: searched in PHP by KnowledgeBase
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('knowledge_passages');
    }
};
