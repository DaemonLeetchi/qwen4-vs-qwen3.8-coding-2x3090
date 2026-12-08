<?php

use App\Http\Controllers\OrderController;
use Illuminate\Support\Facades\Route;

// Routes de l'API (préfixe /api).
Route::get('/orders', [OrderController::class, 'index']);
