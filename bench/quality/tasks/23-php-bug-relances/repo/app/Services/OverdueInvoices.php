<?php

namespace App\Services;

use App\Models\Customer;
use App\Models\Invoice;
use Illuminate\Support\Collection;

/**
 * Factures en retard d'un client.
 */
class OverdueInvoices
{
    /** Évite de refaire la requête quand plusieurs documents sont générés à la suite. */
    private ?Collection $overdue = null;

    public function forCustomer(Customer $customer): Collection
    {
        return $this->overdue ??= Invoice::query()
            ->where('customer_id', $customer->id)
            ->whereNull('paid_at')
            ->whereDate('due_date', '<=', today())
            ->orderBy('due_date')
            ->orderBy('id')
            ->get();
    }

    public function totalCents(Customer $customer): int
    {
        return (int) $this->forCustomer($customer)->sum('amount_cents');
    }
}
