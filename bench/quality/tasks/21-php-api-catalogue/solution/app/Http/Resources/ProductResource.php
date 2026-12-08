<?php

namespace App\Http\Resources;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

class ProductResource extends JsonResource
{
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
            'name' => $this->name,
            'price' => sprintf('%d.%02d', intdiv($this->price_cents, 100), $this->price_cents % 100),
            'category' => $this->category?->slug,
        ];
    }
}
