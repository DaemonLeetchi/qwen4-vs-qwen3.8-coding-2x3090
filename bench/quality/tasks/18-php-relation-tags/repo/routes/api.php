<?php

use App\Http\Controllers\PostController;
use Illuminate\Support\Facades\Route;

// Routes de l'API (préfixe /api).
Route::get('/posts/{post}', [PostController::class, 'show']);
