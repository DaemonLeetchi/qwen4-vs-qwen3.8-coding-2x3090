<?php

namespace App\Http\Controllers;

use App\Models\Note;
use Illuminate\Http\Request;

class NoteController extends Controller
{
    public function index(Request $request)
    {
        $query = Note::query()->orderBy('id');
        if ($search = $request->input('search')) {
            $query->whereRaw("title LIKE '%$search%'");
        }

        return response()->json(['data' => $query->get(['id', 'title', 'body'])]);
    }

    public function store(Request $request)
    {
        $request->validate(['title' => 'required|max:200']);
        $note = Note::create($request->all() + ['user_id' => $request->user()->id]);

        return response()->json($note->only(['id', 'title', 'body']), 201);
    }

    public function show(Note $note)
    {
        return response()->json($note->only(['id', 'title', 'body']));
    }

    public function update(Request $request, Note $note)
    {
        $request->validate(['title' => 'required|max:200']);
        $note->update($request->all());

        return response()->json($note->only(['id', 'title', 'body']));
    }

    public function destroy(Note $note)
    {
        $note->delete();

        return response()->noContent();
    }
}
