<?php

namespace App\Http\Controllers;

use App\Models\Event;
use Illuminate\Http\Request;

class RegistrationController extends Controller
{
    public function store(Request $request, Event $event)
    {
        $data = $request->validate([
            'name' => 'required',
            'email' => 'required',
        ]);

        $registration = $event->registrations()->create($data + ['phone' => $request->input('phone')]);

        return response()->json($registration->only(['id', 'name', 'email', 'phone']), 201);
    }
}
