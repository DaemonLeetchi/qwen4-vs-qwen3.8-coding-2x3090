<?php

namespace App\Http\Controllers;

use App\Http\Requests\StoreRegistrationRequest;
use App\Models\Event;

class RegistrationController extends Controller
{
    public function store(StoreRegistrationRequest $request, Event $event)
    {
        $data = $request->validated();
        $registration = $event->registrations()->create([
            'name' => $data['name'],
            'email' => $data['email'],
            'phone' => $data['phone'] ?? null,
        ]);

        return response()->json($registration->only(['id', 'name', 'email', 'phone']), 201);
    }
}
