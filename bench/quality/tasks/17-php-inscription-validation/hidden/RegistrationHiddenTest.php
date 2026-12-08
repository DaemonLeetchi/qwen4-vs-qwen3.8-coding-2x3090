<?php

namespace Tests\Hidden;

use App\Models\Event;
use App\Models\Registration;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class RegistrationHiddenTest extends TestCase
{
    use RefreshDatabase;

    private function event(array $attrs = []): Event
    {
        return Event::forceCreate($attrs + ['title' => 'Meetup', 'capacity' => 10, 'starts_at' => now()->addWeek()]);
    }

    private function register(Event $event, array $data)
    {
        return $this->postJson("/api/events/{$event->id}/registrations", $data);
    }

    public function test_form_request_exists(): void
    {
        $this->assertTrue(class_exists(\App\Http\Requests\StoreRegistrationRequest::class));
        $this->assertTrue(is_subclass_of(\App\Http\Requests\StoreRegistrationRequest::class, FormRequest::class));
    }

    public function test_success_returns_201_and_normalized_values(): void
    {
        $e = $this->event();
        $r = $this->register($e, ['name' => '  Alice Martin ', 'email' => 'Alice@Example.COM', 'phone' => '06 12.34-56 78']);
        $r->assertStatus(201)->assertJson(['name' => 'Alice Martin', 'email' => 'alice@example.com', 'phone' => '0612345678']);
        $this->assertIsInt($r->json('id'));
        $this->assertDatabaseHas('registrations', ['event_id' => $e->id, 'email' => 'alice@example.com', 'phone' => '0612345678']);
    }

    public function test_phone_is_optional(): void
    {
        $r = $this->register($this->event(), ['name' => 'Bob', 'email' => 'bob@example.com']);
        $r->assertStatus(201)->assertJson(['phone' => null]);
    }

    public function test_name_rules(): void
    {
        $e = $this->event();
        $this->register($e, ['email' => 'a@example.com'])->assertStatus(422)->assertJsonValidationErrors('name');
        $this->register($e, ['name' => ' A ', 'email' => 'a@example.com'])->assertStatus(422)->assertJsonValidationErrors('name');
        $this->register($e, ['name' => str_repeat('x', 101), 'email' => 'a@example.com'])->assertStatus(422)->assertJsonValidationErrors('name');
        $this->register($e, ['name' => ['x', 'y'], 'email' => 'a@example.com'])->assertStatus(422)->assertJsonValidationErrors('name');
        $this->register($e, ['name' => str_repeat('x', 100), 'email' => 'a@example.com'])->assertStatus(201);
        $this->assertSame(1, Registration::count());
    }

    public function test_email_rules(): void
    {
        $e = $this->event();
        $this->register($e, ['name' => 'Bob'])->assertStatus(422)->assertJsonValidationErrors('email');
        $this->register($e, ['name' => 'Bob', 'email' => 'pas-un-email'])->assertStatus(422)->assertJsonValidationErrors('email');
        $this->assertSame(0, Registration::count());
    }

    public function test_email_unique_per_event_case_insensitive(): void
    {
        $e1 = $this->event();
        $e2 = $this->event(['title' => 'Autre']);
        $this->register($e1, ['name' => 'Bob', 'email' => 'bob@example.com'])->assertStatus(201);
        $this->register($e1, ['name' => 'Bob 2', 'email' => 'BOB@example.com'])->assertStatus(422)->assertJsonValidationErrors('email');
        $this->register($e2, ['name' => 'Bob', 'email' => 'Bob@Example.com'])->assertStatus(201);
        $this->assertSame(2, Registration::count());
    }

    public function test_phone_rules(): void
    {
        $e = $this->event();
        foreach (['0612', '1612345678', '06123456789', '06 12 34 56 7a', '+33612345678'] as $i => $bad) {
            $this->register($e, ['name' => 'Bob', 'email' => "b$i@example.com", 'phone' => $bad])
                ->assertStatus(422)->assertJsonValidationErrors('phone');
        }
        $this->assertSame(0, Registration::count());
    }

    public function test_full_event_is_rejected(): void
    {
        $e = $this->event(['capacity' => 2]);
        $this->register($e, ['name' => 'Un', 'email' => '1@example.com'])->assertStatus(201);
        $this->register($e, ['name' => 'Deux', 'email' => '2@example.com'])->assertStatus(201);
        $this->register($e, ['name' => 'Trois', 'email' => '3@example.com'])->assertStatus(422)->assertJsonValidationErrors('event');
        $this->assertSame(2, Registration::count());
    }

    public function test_started_event_is_rejected(): void
    {
        $e = $this->event(['starts_at' => now()->subHour()]);
        $this->register($e, ['name' => 'Bob', 'email' => 'bob@example.com'])->assertStatus(422)->assertJsonValidationErrors('event');
        $this->assertSame(0, Registration::count());
    }

    public function test_unknown_event_is_404(): void
    {
        $this->postJson('/api/events/999/registrations', ['name' => 'Bob', 'email' => 'b@example.com'])->assertStatus(404);
    }
}
