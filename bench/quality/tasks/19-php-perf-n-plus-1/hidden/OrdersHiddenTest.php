<?php

namespace Tests\Hidden;

use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class OrdersHiddenTest extends TestCase
{
    use RefreshDatabase;

    /** Jeu de données déterministe ; retourne la réponse attendue, calculée indépendamment. */
    private function seedShop(int $orders): array
    {
        $now = now();
        $customers = [];
        for ($c = 1; $c <= 7; $c++) {
            $customers[$c] = ['id' => $c, 'name' => "Client $c", 'email' => "client$c@example.com"];
            DB::table('customers')->insert($customers[$c] + ['created_at' => $now, 'updated_at' => $now]);
        }
        $expected = [];
        $statuses = ['paid', 'pending', 'shipped'];
        for ($o = 1; $o <= $orders; $o++) {
            $cust = $customers[($o * 3) % 7 + 1];
            $status = $statuses[$o % 3];
            DB::table('orders')->insert(['id' => $o, 'customer_id' => $cust['id'], 'reference' => sprintf('CMD-%04d', $o),
                'status' => $status, 'created_at' => $now, 'updated_at' => $now]);
            $count = $o % 4;   // certaines commandes n'ont aucune ligne
            $qty = $total = 0;
            for ($i = 1; $i <= $count; $i++) {
                $q = ($o + $i) % 5 + 1;
                $p = 150 * $i + $o;
                DB::table('order_items')->insert(['order_id' => $o, 'label' => "Article $i", 'quantity' => $q,
                    'unit_price_cents' => $p, 'created_at' => $now, 'updated_at' => $now]);
                $qty += $q;
                $total += $q * $p;
            }
            $expected[] = ['reference' => sprintf('CMD-%04d', $o), 'status' => $status, 'customer' => $cust['name'],
                'customer_email' => $cust['email'], 'items_count' => $count, 'quantity' => $qty, 'total_cents' => $total];
        }

        return $expected;
    }

    private function countQueries(callable $fn): array
    {
        DB::flushQueryLog();
        DB::enableQueryLog();
        $result = $fn();
        $n = count(DB::getQueryLog());
        DB::disableQueryLog();

        return [$result, $n];
    }

    public function test_same_response(): void
    {
        $expected = $this->seedShop(12);
        $this->getJson('/api/orders')->assertOk()->assertExactJson(['data' => $expected]);
    }

    public function test_at_most_three_queries_with_many_orders(): void
    {
        $expected = $this->seedShop(60);
        [$response, $n] = $this->countQueries(fn () => $this->getJson('/api/orders'));
        $response->assertOk()->assertExactJson(['data' => $expected]);
        $this->assertLessThanOrEqual(3, $n, "$n requêtes SQL pour 60 commandes");
    }

    public function test_query_count_does_not_grow(): void
    {
        $this->seedShop(5);
        [, $small] = $this->countQueries(fn () => $this->getJson('/api/orders'));
        DB::table('order_items')->delete();
        DB::table('orders')->delete();
        DB::table('customers')->delete();
        $this->seedShop(40);
        [, $big] = $this->countQueries(fn () => $this->getJson('/api/orders'));
        $this->assertLessThanOrEqual(3, $big);
        $this->assertSame($small, $big);
    }

    public function test_status_filter(): void
    {
        $expected = $this->seedShop(30);
        $paid = array_values(array_filter($expected, fn ($o) => $o['status'] === 'paid'));
        [$response, $n] = $this->countQueries(fn () => $this->getJson('/api/orders?status=paid'));
        $response->assertOk()->assertExactJson(['data' => $paid]);
        $this->assertLessThanOrEqual(3, $n);
    }

    public function test_empty(): void
    {
        $this->getJson('/api/orders')->assertOk()->assertExactJson(['data' => []]);
    }
}
