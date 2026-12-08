<?php

use App\Http\Controllers\ProductController;
use Illuminate\Support\Facades\Route;

// Routes de l'API (préfixe /api).
Route::get('/products', [ProductController::class, 'index']);
