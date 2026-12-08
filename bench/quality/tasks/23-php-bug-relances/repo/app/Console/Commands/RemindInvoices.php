<?php

namespace App\Console\Commands;

use App\Jobs\SendInvoiceReminder;
use App\Models\Customer;
use Illuminate\Console\Command;

class RemindInvoices extends Command
{
    protected $signature = 'invoices:remind';

    protected $description = 'Envoie une relance à chaque client ayant des factures impayées';

    public function handle(): int
    {
        $ids = Customer::query()->whereHas('invoices', fn ($q) => $q->whereNull('paid_at'))->orderBy('id')->pluck('id');
        foreach ($ids as $id) {
            SendInvoiceReminder::dispatch($id);
        }
        $this->info(count($ids).' relance(s) planifiée(s).');

        return self::SUCCESS;
    }
}
