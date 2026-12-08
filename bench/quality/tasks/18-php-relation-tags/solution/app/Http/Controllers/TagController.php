<?php

namespace App\Http\Controllers;

use App\Models\Post;
use App\Models\Tag;
use Illuminate\Http\Request;
use Illuminate\Support\Str;

class TagController extends Controller
{
    public function sync(Request $request, Post $post)
    {
        $data = $request->validate([
            'tags' => ['present', 'array', 'max:10'],
            'tags.*' => ['required', 'string', 'min:1', 'max:30'],
        ]);

        $ids = [];
        foreach ($data['tags'] as $name) {
            $name = trim($name);
            $tag = Tag::firstOrCreate(['slug' => Str::slug($name)], ['name' => $name]);
            $ids[$tag->id] = true;
        }
        $post->tags()->sync(array_keys($ids));

        $tags = $post->tags()->orderBy('name')->get()->map->only(['name', 'slug'])->values();

        return response()->json(['tags' => $tags]);
    }

    public function posts(string $slug)
    {
        $tag = Tag::where('slug', $slug)->firstOrFail();
        $posts = $tag->posts()
            ->whereNotNull('published_at')
            ->where('published_at', '<=', now())
            ->orderByDesc('published_at')
            ->get()
            ->map->only(['title', 'slug'])
            ->values();

        return response()->json(['data' => $posts]);
    }
}
