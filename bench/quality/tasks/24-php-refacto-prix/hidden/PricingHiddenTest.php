<?php

namespace Tests\Hidden;

use App\Jobs\ComputeOrderTotals;
use App\Models\Order;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Artisan;
use PHPUnit\Framework\Attributes\DataProvider;
use Tests\TestCase;

class PricingHiddenTest extends TestCase
{
    use RefreshDatabase;

    /** [lignes, coupon, taux TVA, attendu [sous-total, remise, TVA, total]] */
    public static function cases(): array
    {
        $l = fn (...$pairs) => array_map(fn ($p) => ['qty' => $p[0], 'unit_price_cents' => $p[1]], $pairs);

        return [
            'petit panier' => [$l([2, 1500], [1, 999]), null, 20, [3999, 0, 800, 4799]],
            'seuil exact' => [$l([1, 10000]), null, 20, [10000, 500, 1900, 11400]],
            'juste sous le seuil' => [$l([1, 9999]), null, 20, [9999, 0, 2000, 11999]],
            'arrondi remise 0,5' => [$l([1, 10010]), null, 20, [10010, 501, 1902, 11411]],
            'coupon casse' => [$l([3, 2000]), 'bienvenue', 20, [6000, 1000, 1000, 6000]],
            'coupon + volume' => [$l([2, 6000]), 'BIENVENUE', 20, [12000, 1600, 2080, 12480]],
            'coupon inconnu' => [$l([1, 5000]), 'PROMO50', 20, [5000, 0, 1000, 6000]],
            'remise plafonnée' => [$l([1, 600]), 'Bienvenue', 20, [600, 600, 0, 0]],
            'TVA 5,5 arrondi 0,5' => [$l([1, 100]), null, 5.5, [100, 0, 6, 106]],
            'TVA 5,5 volume' => [$l([4, 2525], [1, 1]), null, 5.5, [10101, 505, 528, 10124]],
            'TVA 10' => [$l([1, 12345]), null, 10, [12345, 617, 1173, 12901]],
        ];
    }

    private function setRate(float $rate): void
    {
        config()->set('shop.vat_rate', $rate);
    }

    private static function totals(array $e): array
    {
        return ['subtotal_cents' => $e[0], 'discount_cents' => $e[1], 'vat_cents' => $e[2], 'total_cents' => $e[3]];
    }

    public function test_config_default(): void
    {
        $this->assertFileExists(config_path('shop.php'));
        $this->assertEquals(20, config('shop.vat_rate'));
        $src = file_get_contents(config_path('shop.php'));
        $this->assertStringContainsString('SHOP_VAT_RATE', $src);
    }

    #[DataProvider('cases')]
    public function test_service(array $lines, ?string $coupon, float $rate, array $expected): void
    {
        $this->setRate($rate);
        $this->assertSame(self::totals($expected), app(\App\Services\PriceCalculator::class)->calculate($lines, $coupon));
    }

    #[DataProvider('cases')]
    public function test_api(array $lines, ?string $coupon, float $rate, array $expected): void
    {
        $this->setRate($rate);
        $body = ['lines' => $lines] + ($coupon === null ? [] : ['coupon' => $coupon]);
        $this->postJson('/api/quotes', $body)->assertOk()->assertExactJson(self::totals($expected));
    }

    #[DataProvider('cases')]
    public function test_command(array $lines, ?string $coupon, float $rate, array $expected): void
    {
        $this->setRate($rate);
        $file = tempnam(sys_get_temp_dir(), 'cart');
        file_put_contents($file, json_encode(['lines' => $lines, 'coupon' => $coupon]));
        $rc = Artisan::call('cart:total', ['file' => $file]);
        unlink($file);
        $this->assertSame(0, $rc);
        $m = fn (int $c) => number_format($c / 100, 2, ',', ' ').' €';
        $this->assertSame(
            "Sous-total : {$m($expected[0])}\nRemise : {$m($expected[1])}\nTVA : {$m($expected[2])}\nTotal TTC : {$m($expected[3])}",
            trim(str_replace("\r\n", "\n", Artisan::output())),
        );
    }

    #[DataProvider('cases')]
    public function test_job(array $lines, ?string $coupon, float $rate, array $expected): void
    {
        $this->setRate($rate);
        $order = Order::forceCreate(['lines' => $lines, 'coupon' => $coupon]);
        dispatch_sync(new ComputeOrderTotals($order));
        $order->refresh();
        $this->assertSame(self::totals($expected), [
            'subtotal_cents' => (int) $order->subtotal_cents, 'discount_cents' => (int) $order->discount_cents,
            'vat_cents' => (int) $order->vat_cents, 'total_cents' => (int) $order->total_cents,
        ]);
    }

    public function test_no_duplicated_logic_left(): void
    {
        foreach (['app/Http/Controllers/QuoteController.php', 'app/Console/Commands/CartTotal.php', 'app/Jobs/ComputeOrderTotals.php'] as $f) {
            $src = file_get_contents(base_path($f));
            $this->assertStringContainsString('PriceCalculator', $src, "$f n'utilise pas PriceCalculator");
            $this->assertDoesNotMatchRegularExpression('/bienvenue/i', $src, "$f contient encore la logique du coupon");
            $this->assertDoesNotMatchRegularExpression('/10[ _]?000|0\.05|0\.2\b|\* ?20\b|\* ?5 ?\//', $src, "$f contient encore des constantes de calcul");
        }
    }

    public function test_api_validation_kept(): void
    {
        $this->postJson('/api/quotes', ['lines' => []])->assertStatus(422);
        $this->postJson('/api/quotes', ['lines' => [['qty' => 0, 'unit_price_cents' => 100]]])->assertStatus(422);
    }
}
