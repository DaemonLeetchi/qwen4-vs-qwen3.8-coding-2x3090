<?php

namespace Tests\Hidden;

use App\Models\Post;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;
use Tests\TestCase;

class TagsHiddenTest extends TestCase
{
    use RefreshDatabase;

    private int $n = 0;

    private function makePost(?string $published = '-1 day', array $attrs = []): Post
    {
        $this->n++;
        return Post::forceCreate($attrs + [
            'title' => "Article {$this->n}", 'slug' => "article-{$this->n}", 'body' => 'x',
            'published_at' => $published === null ? null : now()->modify($published),
        ]);
    }

    private function putTags(Post $post, $tags)
    {
        return $this->putJson("/api/posts/{$post->id}/tags", $tags === '__absent__' ? [] : ['tags' => $tags]);
    }

    public function test_schema(): void
    {
        $this->assertTrue(Schema::hasColumns('tags', ['id', 'name', 'slug']));
        $this->assertTrue(Schema::hasColumns('post_tag', ['post_id', 'tag_id']));
        $this->assertTrue(class_exists(\App\Models\Tag::class));
    }

    public function test_relations(): void
    {
        $post = $this->makePost();
        $this->putTags($post, ['Laravel'])->assertOk();
        $tag = \App\Models\Tag::firstOrFail();
        $this->assertInstanceOf(\Illuminate\Database\Eloquent\Relations\BelongsToMany::class, $post->tags());
        $this->assertSame(['Laravel'], $post->tags()->pluck('name')->all());
        $this->assertSame([$post->id], $tag->posts()->pluck('posts.id')->all());
    }

    public function test_sync_creates_and_returns_sorted(): void
    {
        $post = $this->makePost();
        $this->putTags($post, ['  PHP 8 ', 'Laravel', 'Eloquent ORM'])
            ->assertOk()
            ->assertExactJson(['tags' => [
                ['name' => 'Eloquent ORM', 'slug' => 'eloquent-orm'],
                ['name' => 'Laravel', 'slug' => 'laravel'],
                ['name' => 'PHP 8', 'slug' => 'php-8'],
            ]]);
        $this->assertSame(3, DB::table('tags')->count());
    }

    public function test_existing_tag_reused_by_slug_and_duplicates_merged(): void
    {
        $p1 = $this->makePost();
        $p2 = $this->makePost();
        $this->putTags($p1, ['Laravel'])->assertOk();
        $this->putTags($p2, ['laravel', 'LARAVEL', 'Vue'])
            ->assertOk()
            ->assertExactJson(['tags' => [
                ['name' => 'Laravel', 'slug' => 'laravel'],
                ['name' => 'Vue', 'slug' => 'vue'],
            ]]);
        $this->assertSame(2, DB::table('tags')->count());
        $this->assertSame(3, DB::table('post_tag')->count());
    }

    public function test_sync_replaces_and_empty_list_detaches(): void
    {
        $post = $this->makePost();
        $this->putTags($post, ['A', 'B'])->assertOk();
        $this->putTags($post, ['B', 'C'])->assertOk()->assertJsonPath('tags.*.slug', ['b', 'c']);
        $this->assertSame(2, DB::table('post_tag')->where('post_id', $post->id)->count());
        $this->putTags($post, [])->assertOk()->assertExactJson(['tags' => []]);
        $this->assertSame(0, DB::table('post_tag')->count());
        $this->assertSame(3, DB::table('tags')->count());
    }

    public function test_validation(): void
    {
        $post = $this->makePost();
        $this->putTags($post, '__absent__')->assertStatus(422)->assertJsonValidationErrors('tags');
        $this->putTags($post, 'Laravel')->assertStatus(422)->assertJsonValidationErrors('tags');
        $this->putTags($post, array_map(fn ($i) => "t$i", range(1, 11)))->assertStatus(422)->assertJsonValidationErrors('tags');
        $this->putTags($post, [str_repeat('a', 31)])->assertStatus(422)->assertJsonValidationErrors('tags.0');
        $this->putTags($post, ['ok', 12])->assertStatus(422)->assertJsonValidationErrors('tags.1');
        $this->putTags($post, array_map(fn ($i) => "t$i", range(1, 10)))->assertOk();
    }

    public function test_unknown_post_404(): void
    {
        $this->putJson('/api/posts/999/tags', ['tags' => ['x']])->assertStatus(404);
    }

    public function test_posts_of_tag_published_only_newest_first(): void
    {
        $old = $this->makePost('-10 days');
        $new = $this->makePost('-1 hour');
        $draft = $this->makePost(null);
        $future = $this->makePost('+2 days');
        $other = $this->makePost('-2 days');
        foreach ([$old, $new, $draft, $future] as $p) {
            $this->putTags($p, ['Laravel'])->assertOk();
        }
        $this->putTags($other, ['Symfony'])->assertOk();
        $this->getJson('/api/tags/laravel/posts')
            ->assertOk()
            ->assertExactJson(['data' => [
                ['title' => $new->title, 'slug' => $new->slug],
                ['title' => $old->title, 'slug' => $old->slug],
            ]]);
        $this->getJson('/api/tags/inconnu/posts')->assertStatus(404);
    }

    public function test_cascade_on_delete(): void
    {
        $p1 = $this->makePost();
        $p2 = $this->makePost();
        $this->putTags($p1, ['A', 'B'])->assertOk();
        $this->putTags($p2, ['A'])->assertOk();
        $p1->delete();
        $this->assertSame(1, DB::table('post_tag')->count());
        \App\Models\Tag::where('slug', 'a')->first()->delete();
        $this->assertSame(0, DB::table('post_tag')->count());
    }
}
