<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;

class QuoteController extends Controller
{
    public function store(Request $request)
    {
        $data = $request->validate([
            'lines' => ['required', 'array', 'min:1'],
            'lines.*.qty' => ['required', 'integer', 'min:1'],
            'lines.*.unit_price_cents' => ['required', 'integer', 'min:0'],
            'coupon' => ['nullable', 'string'],
        ]);

        $subtotal = 0;
        foreach ($data['lines'] as $line) {
            $subtotal += $line['qty'] * $line['unit_price_cents'];
        }
        $discount = 0;
        if ($subtotal >= 10000) {
            $discount = (int) round($subtotal * 0.05);
        }
        if (($data['coupon'] ?? null) === 'BIENVENUE') {
            $discount += 1000;
        }
        $discount = min($discount, $subtotal);
        $base = $subtotal - $discount;
        $vat = (int) round($base * 0.2);

        return response()->json([
            'subtotal_cents' => $subtotal,
            'discount_cents' => $discount,
            'vat_cents' => $vat,
            'total_cents' => $base + $vat,
        ]);
    }
}
