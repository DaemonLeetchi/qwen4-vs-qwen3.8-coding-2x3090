<?php

namespace App\Http\Controllers;

use App\Models\Order;
use Illuminate\Http\Request;

class OrderController extends Controller
{
    public function index(Request $request)
    {
        $query = Order::query()->with(['customer', 'items'])->orderBy('id');
        if ($request->filled('status')) {
            $query->where('status', $request->input('status'));
        }

        $data = [];
        foreach ($query->get() as $order) {
            $data[] = [
                'reference' => $order->reference,
                'status' => $order->status,
                'customer' => $order->customer->name,
                'customer_email' => $order->customer->email,
                'items_count' => $order->items->count(),
                'quantity' => (int) $order->items->sum('quantity'),
                'total_cents' => $order->totalCents(),
            ];
        }

        return response()->json(['data' => $data]);
    }
}
