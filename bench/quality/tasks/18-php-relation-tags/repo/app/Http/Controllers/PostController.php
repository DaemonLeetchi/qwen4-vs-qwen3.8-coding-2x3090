<?php

namespace App\Http\Controllers;

use App\Models\Post;

class PostController extends Controller
{
    public function show(Post $post)
    {
        return response()->json($post->only(['id', 'title', 'slug', 'body', 'published_at']));
    }
}
