<?php

use App\Http\Controllers\RegistrationController;
use Illuminate\Support\Facades\Route;

// Routes de l'API (préfixe /api).
Route::post('/events/{event}/registrations', [RegistrationController::class, 'store']);
