<?php

use App\Http\Controllers\NoteController;
use App\Http\Controllers\ProfileController;
use Illuminate\Support\Facades\Route;

// Routes de l'API (préfixe /api).
Route::middleware('auth')->group(function () {
    Route::put('/profile', [ProfileController::class, 'update']);
});

Route::get('/notes', [NoteController::class, 'index']);
Route::post('/notes', [NoteController::class, 'store'])->middleware('auth');
Route::get('/notes/{note}', [NoteController::class, 'show']);
Route::put('/notes/{note}', [NoteController::class, 'update'])->middleware('auth');
Route::delete('/notes/{note}', [NoteController::class, 'destroy']);
