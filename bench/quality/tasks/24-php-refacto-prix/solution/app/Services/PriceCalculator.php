<?php

namespace App\Services;

class PriceCalculator
{
    public const VOLUME_THRESHOLD_CENTS = 10000;
    public const VOLUME_DISCOUNT_PERCENT = 5;
    public const WELCOME_COUPON = 'BIENVENUE';
    public const WELCOME_COUPON_CENTS = 1000;

    /**
     * @param  array<int, array{qty: int, unit_price_cents: int}>  $lines
     * @return array{subtotal_cents: int, discount_cents: int, vat_cents: int, total_cents: int}
     */
    public function calculate(array $lines, ?string $coupon = null): array
    {
        $subtotal = 0;
        foreach ($lines as $line) {
            $subtotal += (int) $line['qty'] * (int) $line['unit_price_cents'];
        }

        $discount = 0;
        if ($subtotal >= self::VOLUME_THRESHOLD_CENTS) {
            $discount = $this->roundHalfUp($subtotal * self::VOLUME_DISCOUNT_PERCENT / 100);
        }
        if ($coupon !== null && strcasecmp($coupon, self::WELCOME_COUPON) === 0) {
            $discount += self::WELCOME_COUPON_CENTS;
        }
        $discount = min($discount, $subtotal);

        $base = $subtotal - $discount;
        $vat = $this->roundHalfUp($base * (float) config('shop.vat_rate', 20) / 100);

        return [
            'subtotal_cents' => $subtotal,
            'discount_cents' => $discount,
            'vat_cents' => $vat,
            'total_cents' => $base + $vat,
        ];
    }

    private function roundHalfUp(float $value): int
    {
        return (int) round($value, 0, PHP_ROUND_HALF_UP);
    }
}
