<?php

namespace App\Http\Controllers;

use App\Models\Note;
use Illuminate\Http\Request;

class NoteController extends Controller
{
    private const RULES = ['title' => ['required', 'string', 'max:200'], 'body' => ['nullable', 'string']];

    public function index(Request $request)
    {
        $query = $request->user()->notes()->orderBy('id');
        $search = $request->input('search');
        if (is_string($search) && $search !== '') {
            $pattern = '%'.addcslashes($search, '\\%_').'%';
            $query->whereRaw("title LIKE ? ESCAPE '\\'", [$pattern]);
        }

        return response()->json(['data' => $query->get(['id', 'title', 'body'])]);
    }

    public function store(Request $request)
    {
        $data = $request->validate(self::RULES);
        $note = $request->user()->notes()->create($data);

        return response()->json($note->only(['id', 'title', 'body']), 201);
    }

    public function show(Request $request, Note $note)
    {
        $this->authorizeAccess($request, $note, adminAllowed: true);

        return response()->json($note->only(['id', 'title', 'body']));
    }

    public function update(Request $request, Note $note)
    {
        $this->authorizeAccess($request, $note, adminAllowed: false);
        $note->update($request->validate(self::RULES));

        return response()->json($note->only(['id', 'title', 'body']));
    }

    public function destroy(Request $request, Note $note)
    {
        $this->authorizeAccess($request, $note, adminAllowed: true);
        $note->delete();

        return response()->noContent();
    }

    private function authorizeAccess(Request $request, Note $note, bool $adminAllowed): void
    {
        $user = $request->user();
        $allowed = $note->user_id === $user->id || ($adminAllowed && $user->is_admin);
        abort_unless($allowed, 403);
    }
}
