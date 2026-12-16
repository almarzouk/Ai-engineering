<?php

namespace App\Ai\Search;

use Illuminate\Database\Eloquent\Casts\AsVector;
use Illuminate\Database\Eloquent\Model;

class KnowledgePassage extends Model
{
    protected $guarded = ['id'];

    protected $hidden = ['embedding'];

    protected function casts(): array
    {
        return [
            'embedding' => $this->getConnection()->getDriverName() === 'pgsql' ? AsVector::class : 'array',
        ];
    }
}
