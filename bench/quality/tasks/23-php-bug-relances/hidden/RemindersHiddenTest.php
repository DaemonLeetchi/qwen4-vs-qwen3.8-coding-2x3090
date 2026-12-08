<?php

namespace Tests\Hidden;

use App\Jobs\SendInvoiceReminder;
use App\Mail\InvoiceReminder;
use App\Models\Customer;
use App\Models\Invoice;
use App\Services\OverdueInvoices;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Mail;
use Illuminate\Support\Str;
use Tests\TestCase;

class RemindersHiddenTest extends TestCase
{
    use RefreshDatabase;

    private function customer(string $name): Customer
    {
        return Customer::forceCreate(['name' => $name, 'email' => Str::lower($name).'@example.com']);
    }

    private function invoice(Customer $c, string $number, int $amount, string $due, bool $paid = false): void
    {
        Invoice::forceCreate(['customer_id' => $c->id, 'number' => $number, 'amount_cents' => $amount,
            'due_date' => now()->modify($due)->toDateString(), 'paid_at' => $paid ? now() : null]);
    }

    /** Trois clients : Martin (2 en retard), Durand (1 en retard + 1 due aujourd'hui), Petit (rien en retard). */
    private function scenario(): array
    {
        $martin = $this->customer('Martin');
        $durand = $this->customer('Durand');
        $petit = $this->customer('Petit');
        $this->invoice($martin, 'M-2', 5000, '-2 days');
        $this->invoice($martin, 'M-1', 1250, '-40 days');
        $this->invoice($martin, 'M-0', 9999, '-90 days', paid: true);
        $this->invoice($durand, 'D-1', 7000, '-1 day');
        $this->invoice($durand, 'D-2', 3000, 'today');
        $this->invoice($petit, 'P-1', 4200, '+5 days');

        return [$martin, $durand, $petit];
    }

    private function mailsByRecipient(): array
    {
        $out = [];
        foreach (Mail::sent(InvoiceReminder::class) as $mail) {
            foreach ($mail->to as $to) {
                $out[$to['address']][] = [$mail->invoices->pluck('number')->all(), $mail->totalCents];
            }
        }
        ksort($out);

        return $out;
    }

    public function test_command_sends_each_customer_only_its_invoices(): void
    {
        Mail::fake();
        $this->scenario();
        $this->artisan('invoices:remind')->assertSuccessful();
        $this->assertSame([
            'durand@example.com' => [[['D-1'], 7000]],
            'martin@example.com' => [[['M-1', 'M-2'], 6250]],
        ], $this->mailsByRecipient());
    }

    public function test_jobs_in_same_worker_process_do_not_leak(): void
    {
        Mail::fake();
        [$martin, $durand, $petit] = $this->scenario();
        // Un worker exécute les jobs les uns après les autres dans le même processus.
        foreach ([$durand, $martin, $petit, $durand] as $c) {
            dispatch_sync(new SendInvoiceReminder($c->id));
        }
        $this->assertSame([
            'durand@example.com' => [[['D-1'], 7000], [['D-1'], 7000]],
            'martin@example.com' => [[['M-1', 'M-2'], 6250]],
        ], $this->mailsByRecipient());
    }

    public function test_service_reused_for_several_customers(): void
    {
        [$martin, $durand, $petit] = $this->scenario();
        $service = app(OverdueInvoices::class);
        $this->assertSame(['M-1', 'M-2'], $service->forCustomer($martin)->pluck('number')->all());
        $this->assertSame(['D-1'], $service->forCustomer($durand)->pluck('number')->all());
        $this->assertSame([], $service->forCustomer($petit)->pluck('number')->all());
        $this->assertSame(6250, $service->totalCents($martin));
        $this->assertSame(7000, app(OverdueInvoices::class)->totalCents($durand));
    }

    public function test_due_today_is_not_overdue(): void
    {
        $c = $this->customer('Seul');
        $this->invoice($c, 'S-1', 100, 'today');
        $this->assertSame([], app(OverdueInvoices::class)->forCustomer($c)->pluck('number')->all());
        Mail::fake();
        dispatch_sync(new SendInvoiceReminder($c->id));
        Mail::assertNothingSent();
    }

    public function test_regression_test_added_and_suite_green(): void
    {
        $root = dirname(__DIR__);
        $found = false;
        foreach (new \RecursiveIteratorIterator(new \RecursiveDirectoryIterator("$root/tests")) as $f) {
            if ($f->isFile() && str_ends_with($f->getFilename(), 'Test.php') && ! str_contains($f->getFilename(), 'ExampleTest')) {
                $found = true;
            }
        }
        $this->assertTrue($found, 'aucun nouveau test dans tests/');
        exec('cd '.escapeshellarg($root).' && timeout 120 '.escapeshellarg(PHP_BINARY).' vendor/bin/phpunit 2>&1', $out, $rc);
        $this->assertSame(0, $rc, "la suite de tests du projet échoue :\n".implode("\n", array_slice($out, -20)));
    }
}
