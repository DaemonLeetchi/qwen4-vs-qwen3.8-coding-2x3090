<?php

namespace Tests\Feature;

use App\Mail\InvoiceReminder;
use App\Models\Customer;
use App\Models\Invoice;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Mail;
use Tests\TestCase;

class InvoiceReminderRegressionTest extends TestCase
{
    use RefreshDatabase;

    public function test_each_customer_only_receives_own_overdue_invoices(): void
    {
        Mail::fake();
        $a = Customer::create(['name' => 'Martin', 'email' => 'martin@example.com']);
        $b = Customer::create(['name' => 'Durand', 'email' => 'durand@example.com']);
        Invoice::create(['customer_id' => $a->id, 'number' => 'A1', 'amount_cents' => 100, 'due_date' => now()->subDays(3)]);
        Invoice::create(['customer_id' => $b->id, 'number' => 'B1', 'amount_cents' => 200, 'due_date' => now()->subDays(2)]);
        Invoice::create(['customer_id' => $b->id, 'number' => 'B2', 'amount_cents' => 300, 'due_date' => now()]);

        $this->artisan('invoices:remind')->assertSuccessful();

        Mail::assertSent(InvoiceReminder::class, fn ($m) => $m->hasTo('durand@example.com')
            && $m->invoices->pluck('number')->all() === ['B1'] && $m->totalCents === 200);
        Mail::assertSent(InvoiceReminder::class, fn ($m) => $m->hasTo('martin@example.com')
            && $m->invoices->pluck('number')->all() === ['A1']);
    }
}
