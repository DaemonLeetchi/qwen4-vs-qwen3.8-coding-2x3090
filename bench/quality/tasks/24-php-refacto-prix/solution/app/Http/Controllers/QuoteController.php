<?php

namespace App\Http\Controllers;

use App\Services\PriceCalculator;
use Illuminate\Http\Request;

class QuoteController extends Controller
{
    public function store(Request $request, PriceCalculator $calculator)
    {
        $data = $request->validate([
            'lines' => ['required', 'array', 'min:1'],
            'lines.*.qty' => ['required', 'integer', 'min:1'],
            'lines.*.unit_price_cents' => ['required', 'integer', 'min:0'],
            'coupon' => ['nullable', 'string'],
        ]);

        return response()->json($calculator->calculate($data['lines'], $data['coupon'] ?? null));
    }
}
