<?php

use Illuminate\Support\Facades\Route;

Route::get('/', function () {
    return view('welcome');
});

// AI lab: every file in routes/ai/ adds its routes here, inside the "web" middleware group.
foreach (glob(__DIR__.'/ai/*.php') as $file) {
    require $file;
}
