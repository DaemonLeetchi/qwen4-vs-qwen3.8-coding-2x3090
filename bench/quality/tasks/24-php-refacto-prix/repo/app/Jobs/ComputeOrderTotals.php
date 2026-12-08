<?php

namespace App\Jobs;

use App\Models\Order;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ComputeOrderTotals implements ShouldQueue
{
    use Queueable;

    public function __construct(public Order $order) {}

    public function handle(): void
    {
        $subtotal = array_sum(array_map(fn ($l) => $l['qty'] * $l['unit_price_cents'], $this->order->lines));
        $discount = $subtotal >= 10000 ? intdiv($subtotal * 5, 100) : 0;
        if (strcasecmp((string) $this->order->coupon, 'bienvenue') === 0) {
            $discount += 1000;
        }
        $vat = (int) round($subtotal * 0.20);

        $this->order->update([
            'subtotal_cents' => $subtotal,
            'discount_cents' => $discount,
            'vat_cents' => $vat,
            'total_cents' => $subtotal - $discount + $vat,
        ]);
    }
}
