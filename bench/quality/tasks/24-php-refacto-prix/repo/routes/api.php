<?php

use App\Http\Controllers\QuoteController;
use Illuminate\Support\Facades\Route;

// Routes de l'API (préfixe /api).
Route::post('/quotes', [QuoteController::class, 'store']);
