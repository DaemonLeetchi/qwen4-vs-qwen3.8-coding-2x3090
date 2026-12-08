<?php

namespace App\Console\Commands;

use Illuminate\Console\Command;

class CartTotal extends Command
{
    protected $signature = 'cart:total {file : fichier JSON {"lines": [...], "coupon": ...}}';

    protected $description = 'Calcule le total d\'un panier décrit dans un fichier JSON';

    public function handle(): int
    {
        $cart = json_decode(file_get_contents($this->argument('file')), true);

        $subtotal = 0;
        foreach ($cart['lines'] as $line) {
            $subtotal += $line['qty'] * $line['unit_price_cents'];
        }
        // remise de volume au-delà de 100 €
        $discount = $subtotal > 10000 ? (int) floor($subtotal * 5 / 100) : 0;
        if (strtoupper($cart['coupon'] ?? '') === 'BIENVENUE') {
            $discount += 1000;
        }
        $base = max($subtotal - $discount, 0);
        $vat = (int) floor($base * 20 / 100);

        $this->line('Sous-total : '.$this->money($subtotal));
        $this->line('Remise : '.$this->money(min($discount, $subtotal)));
        $this->line('TVA : '.$this->money($vat));
        $this->line('Total TTC : '.$this->money($base + $vat));

        return self::SUCCESS;
    }

    private function money(int $cents): string
    {
        return number_format($cents / 100, 2, ',', ' ').' €';
    }
}
