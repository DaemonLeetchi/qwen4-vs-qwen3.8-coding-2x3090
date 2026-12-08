<?php

use App\Http\Controllers\PostController;
use App\Http\Controllers\TagController;
use Illuminate\Support\Facades\Route;

// Routes de l'API (préfixe /api).
Route::get('/posts/{post}', [PostController::class, 'show']);
Route::put('/posts/{post}/tags', [TagController::class, 'sync']);
Route::get('/tags/{slug}/posts', [TagController::class, 'posts']);
