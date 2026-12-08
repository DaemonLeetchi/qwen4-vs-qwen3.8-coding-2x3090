<?php

namespace App\Console\Commands;

use App\Services\PriceCalculator;
use Illuminate\Console\Command;

class CartTotal extends Command
{
    protected $signature = 'cart:total {file : fichier JSON {"lines": [...], "coupon": ...}}';

    protected $description = 'Calcule le total d\'un panier décrit dans un fichier JSON';

    public function handle(PriceCalculator $calculator): int
    {
        $cart = json_decode(file_get_contents($this->argument('file')), true);
        $totals = $calculator->calculate($cart['lines'], $cart['coupon'] ?? null);

        $this->line('Sous-total : '.$this->money($totals['subtotal_cents']));
        $this->line('Remise : '.$this->money($totals['discount_cents']));
        $this->line('TVA : '.$this->money($totals['vat_cents']));
        $this->line('Total TTC : '.$this->money($totals['total_cents']));

        return self::SUCCESS;
    }

    private function money(int $cents): string
    {
        return number_format($cents / 100, 2, ',', ' ').' €';
    }
}
