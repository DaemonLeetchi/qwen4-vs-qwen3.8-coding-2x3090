<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Order extends Model
{
    protected $fillable = ['lines', 'coupon', 'subtotal_cents', 'discount_cents', 'vat_cents', 'total_cents'];

    protected function casts(): array
    {
        return ['lines' => 'array'];
    }
}
