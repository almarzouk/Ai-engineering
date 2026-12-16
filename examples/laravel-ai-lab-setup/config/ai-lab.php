<?php

// Which provider and model the lab agents use. Values come from the environment, never from code.
return [
    'provider' => env('AI_LAB_PROVIDER'), // a key of config/ai.php "providers"; null means ai.default
    'model' => env('AI_LAB_MODEL'),       // null means the provider's default text model
];
