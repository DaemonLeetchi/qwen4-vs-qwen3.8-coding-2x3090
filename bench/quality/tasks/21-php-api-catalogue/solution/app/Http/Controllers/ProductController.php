<?php

namespace App\Http\Controllers;

use App\Http\Resources\ProductResource;
use App\Models\Product;
use Illuminate\Http\Request;

class ProductController extends Controller
{
    private const SORTS = ['name' => 'name', 'price' => 'price_cents', 'created_at' => 'created_at'];

    public function index(Request $request)
    {
        $data = $request->validate([
            'category' => ['nullable', 'string'],
            'min_price' => ['nullable', 'numeric', 'min:0'],
            'max_price' => ['nullable', 'numeric', 'min:0'],
            'q' => ['nullable', 'string'],
            'sort' => ['nullable', 'in:name,-name,price,-price,created_at,-created_at'],
            'per_page' => ['nullable', 'integer', 'min:1'],
        ]);

        $query = Product::query()->with('category')->where('is_active', true);
        if (! empty($data['category'])) {
            $query->whereHas('category', fn ($c) => $c->where('slug', $data['category']));
        }
        if (isset($data['min_price'])) {
            $query->where('price_cents', '>=', (int) round($data['min_price'] * 100));
        }
        if (isset($data['max_price'])) {
            $query->where('price_cents', '<=', (int) round($data['max_price'] * 100));
        }
        if (! empty($data['q'])) {
            $query->whereRaw('LOWER(name) LIKE ?', ['%'.mb_strtolower($data['q']).'%']);
        }

        $sort = $data['sort'] ?? 'name';
        $desc = str_starts_with($sort, '-');
        $query->orderBy(self::SORTS[ltrim($sort, '-')], $desc ? 'desc' : 'asc')->orderBy('id');

        $perPage = min((int) ($data['per_page'] ?? 15), 50);

        return ProductResource::collection($query->paginate($perPage)->withQueryString());
    }
}
