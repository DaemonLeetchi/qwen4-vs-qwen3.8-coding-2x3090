<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class OrderItem extends Model
{
    protected $fillable = ['order_id', 'label', 'quantity', 'unit_price_cents'];

    public function order(): BelongsTo
    {
        return $this->belongsTo(Order::class);
    }
}
