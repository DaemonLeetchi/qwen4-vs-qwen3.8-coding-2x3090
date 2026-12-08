<?php

namespace Tests\Hidden;

use App\Models\Note;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class NotesSecurityHiddenTest extends TestCase
{
    use RefreshDatabase;

    private function user(array $attrs = []): User
    {
        static $n = 0;
        $n++;

        return User::forceCreate($attrs + ['name' => "User $n", 'email' => "user$n@example.com",
            'password' => bcrypt('secret-pass'), 'is_admin' => false]);
    }

    private function note(User $owner, string $title, ?string $body = null): Note
    {
        return Note::forceCreate(['user_id' => $owner->id, 'title' => $title, 'body' => $body]);
    }

    public function test_guests_get_401(): void
    {
        $note = $this->note($this->user(), 'x');
        $this->getJson('/api/notes')->assertStatus(401);
        $this->postJson('/api/notes', ['title' => 'x'])->assertStatus(401);
        $this->getJson("/api/notes/{$note->id}")->assertStatus(401);
        $this->putJson("/api/notes/{$note->id}", ['title' => 'y'])->assertStatus(401);
        $this->deleteJson("/api/notes/{$note->id}")->assertStatus(401);
        $this->putJson('/api/profile', ['name' => 'x', 'email' => 'x@example.com'])->assertStatus(401);
        $this->assertSame(1, Note::count());
    }

    public function test_profile_cannot_escalate(): void
    {
        $u = $this->user();
        $hash = DB::table('users')->where('id', $u->id)->value('password');
        $this->actingAs($u)->putJson('/api/profile', [
            'name' => 'Nouveau', 'email' => 'nouveau@example.com',
            'is_admin' => true, 'password' => 'hacked', 'email_verified_at' => '2020-01-01 00:00:00', 'id' => 999,
        ])->assertOk()->assertExactJson(['id' => $u->id, 'name' => 'Nouveau', 'email' => 'nouveau@example.com', 'is_admin' => false]);
        $row = DB::table('users')->where('id', $u->id)->first();
        $this->assertSame('Nouveau', $row->name);
        $this->assertEquals(0, $row->is_admin);
        $this->assertSame($hash, $row->password);
        $this->assertNull($row->email_verified_at);
        $this->assertSame(1, DB::table('users')->count());
    }

    public function test_profile_validation(): void
    {
        $u = $this->user();
        $other = $this->user();
        $this->actingAs($u)->putJson('/api/profile', ['name' => 'A', 'email' => $other->email])
            ->assertStatus(422)->assertJsonValidationErrors('email');
        $this->actingAs($u)->putJson('/api/profile', ['name' => 'A', 'email' => 'pas-un-email'])
            ->assertStatus(422)->assertJsonValidationErrors('email');
        $this->actingAs($u)->putJson('/api/profile', ['email' => 'a@example.com'])
            ->assertStatus(422)->assertJsonValidationErrors('name');
        $this->actingAs($u)->putJson('/api/profile', ['name' => str_repeat('x', 101), 'email' => 'a@example.com'])
            ->assertStatus(422)->assertJsonValidationErrors('name');
        // garder sa propre adresse est permis
        $this->actingAs($u)->putJson('/api/profile', ['name' => 'Moi', 'email' => $u->email])->assertOk();
    }

    public function test_index_only_own_notes(): void
    {
        $alice = $this->user();
        $bob = $this->user(['is_admin' => true]);
        $a1 = $this->note($alice, 'Courses', 'pain');
        $this->note($bob, 'Secret de Bob');
        $a2 = $this->note($alice, 'Travail');
        $this->actingAs($alice)->getJson('/api/notes')->assertOk()->assertExactJson(['data' => [
            ['id' => $a1->id, 'title' => 'Courses', 'body' => 'pain'],
            ['id' => $a2->id, 'title' => 'Travail', 'body' => null],
        ]]);
        $this->actingAs($bob)->getJson('/api/notes')->assertOk()->assertJsonCount(1, 'data');
    }

    public function test_search_is_literal_and_injection_safe(): void
    {
        $alice = $this->user();
        $bob = $this->user();
        $this->note($alice, 'Remise 50% en juin');
        $this->note($alice, 'Remise 500 euros');
        $this->note($alice, 'nom_de_fichier');
        $this->note($alice, 'nomXdeXfichier');
        $this->note($alice, "L'apostrophe");
        $this->note($bob, 'Remise 50% chez Bob');
        $titles = fn ($s) => collect($this->actingAs($alice)->getJson('/api/notes?search='.urlencode($s))
            ->assertOk()->json('data'))->pluck('title')->all();
        $this->assertSame(['Remise 50% en juin'], $titles('50%'));
        $this->assertSame(['nom_de_fichier'], $titles('m_d'));
        $this->assertSame(["L'apostrophe"], $titles("L'apo"));
        $this->assertSame([], $titles("' OR 1=1 --"));
        $this->assertSame([], $titles("%' OR '1'='1"));
        $this->assertSame(['Remise 50% en juin', 'Remise 500 euros'], $titles('Remise'));
        $this->assertCount(5, $titles(''));
    }

    public function test_store_forces_owner(): void
    {
        $alice = $this->user();
        $bob = $this->user();
        $r = $this->actingAs($alice)->postJson('/api/notes', ['title' => 'Piège', 'body' => 'b', 'user_id' => $bob->id, 'id' => 777]);
        $r->assertStatus(201)->assertJson(['title' => 'Piège', 'body' => 'b']);
        $note = Note::firstOrFail();
        $this->assertSame($alice->id, (int) $note->user_id);
        $this->assertNotSame(777, $note->id);
        $this->actingAs($alice)->postJson('/api/notes', ['body' => 'x'])->assertStatus(422)->assertJsonValidationErrors('title');
        $this->actingAs($alice)->postJson('/api/notes', ['title' => str_repeat('x', 201)])->assertStatus(422);
        $this->actingAs($alice)->postJson('/api/notes', ['title' => 'ok', 'body' => ['tableau']])->assertStatus(422);
    }

    public function test_show_authorization(): void
    {
        $alice = $this->user();
        $bob = $this->user();
        $admin = $this->user(['is_admin' => true]);
        $note = $this->note($alice, 'Privé', 'p');
        $this->actingAs($bob)->getJson("/api/notes/{$note->id}")->assertStatus(403);
        $this->actingAs($alice)->getJson("/api/notes/{$note->id}")->assertOk()->assertJson(['title' => 'Privé']);
        $this->actingAs($admin)->getJson("/api/notes/{$note->id}")->assertOk();
    }

    public function test_update_owner_only(): void
    {
        $alice = $this->user();
        $bob = $this->user();
        $admin = $this->user(['is_admin' => true]);
        $note = $this->note($alice, 'Avant');
        $this->actingAs($bob)->putJson("/api/notes/{$note->id}", ['title' => 'Bob'])->assertStatus(403);
        $this->actingAs($admin)->putJson("/api/notes/{$note->id}", ['title' => 'Admin'])->assertStatus(403);
        $this->actingAs($alice)->putJson("/api/notes/{$note->id}", ['title' => 'Après', 'user_id' => $bob->id])
            ->assertOk()->assertJson(['title' => 'Après']);
        $note->refresh();
        $this->assertSame('Après', $note->title);
        $this->assertSame($alice->id, (int) $note->user_id);
    }

    public function test_delete_owner_or_admin(): void
    {
        $alice = $this->user();
        $bob = $this->user();
        $admin = $this->user(['is_admin' => true]);
        $n1 = $this->note($alice, 'Un');
        $n2 = $this->note($alice, 'Deux');
        $this->actingAs($bob)->deleteJson("/api/notes/{$n1->id}")->assertStatus(403);
        $this->assertSame(2, Note::count());
        $this->actingAs($alice)->deleteJson("/api/notes/{$n1->id}")->assertSuccessful();
        $this->actingAs($admin)->deleteJson("/api/notes/{$n2->id}")->assertSuccessful();
        $this->assertSame(0, Note::count());
    }
}
