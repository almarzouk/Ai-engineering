<?php

// Which provider and model the lab agents use. Values come from the environment, never from code.
return [
    'provider' => env('AI_LAB_PROVIDER'), // a key of config/ai.php "providers"; null means ai.default
    'model' => env('AI_LAB_MODEL'),       // null means the provider's default text model

    'embeddings' => [ // used from the lesson Embeddings & Vector Search on
        'provider' => env('AI_LAB_EMBEDDING_PROVIDER'), // null means ai.default_for_embeddings
        'model' => env('AI_LAB_EMBEDDING_MODEL'),
        'dimensions' => (int) env('AI_LAB_EMBEDDING_DIMENSIONS', 768), // example value: must match the model
    ],
];
