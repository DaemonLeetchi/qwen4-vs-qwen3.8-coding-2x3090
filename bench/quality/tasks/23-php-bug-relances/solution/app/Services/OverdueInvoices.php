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
    /** Cache par client : le service est un singleton qui vit aussi longtemps que le worker. */
    private array $overdue = [];

    public function forCustomer(Customer $customer): Collection
    {
        // Pas de cache entre deux jours : la date du jour fait partie de la clé.
        $key = $customer->id.'|'.now()->toDateString();

        return $this->overdue[$key] ??= Invoice::query()
            ->where('customer_id', $customer->id)
            ->whereNull('paid_at')
            ->whereDate('due_date', '<', today())
            ->orderBy('due_date')
            ->orderBy('id')
            ->get();
    }

    public function totalCents(Customer $customer): int
    {
        return (int) $this->forCustomer($customer)->sum('amount_cents');
    }
}
