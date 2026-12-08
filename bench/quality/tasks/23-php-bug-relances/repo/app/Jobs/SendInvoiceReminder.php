<?php

namespace App\Jobs;

use App\Mail\InvoiceReminder;
use App\Models\Customer;
use App\Services\OverdueInvoices;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;
use Illuminate\Support\Facades\Mail;

class SendInvoiceReminder implements ShouldQueue
{
    use Queueable;

    public function __construct(public int $customerId) {}

    public function handle(OverdueInvoices $overdue): void
    {
        $customer = Customer::findOrFail($this->customerId);
        $invoices = $overdue->forCustomer($customer);
        if ($invoices->isEmpty()) {
            return;
        }

        Mail::to($customer->email)->send(new InvoiceReminder($customer, $invoices, $overdue->totalCents($customer)));
    }
}
