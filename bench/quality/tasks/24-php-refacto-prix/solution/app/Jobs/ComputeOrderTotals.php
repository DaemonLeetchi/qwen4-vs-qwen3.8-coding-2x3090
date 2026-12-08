<?php

namespace App\Jobs;

use App\Models\Order;
use App\Services\PriceCalculator;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Foundation\Queue\Queueable;

class ComputeOrderTotals implements ShouldQueue
{
    use Queueable;

    public function __construct(public Order $order) {}

    public function handle(PriceCalculator $calculator): void
    {
        $this->order->update($calculator->calculate($this->order->lines, $this->order->coupon));
    }
}
