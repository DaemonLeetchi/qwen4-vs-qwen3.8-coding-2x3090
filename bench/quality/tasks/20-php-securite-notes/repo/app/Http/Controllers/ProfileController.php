<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

class ProfileController extends Controller
{
    public function update(Request $request)
    {
        $user = $request->user();
        $user->update($request->all());

        return response()->json($user->only(['id', 'name', 'email', 'is_admin']));
    }
}
