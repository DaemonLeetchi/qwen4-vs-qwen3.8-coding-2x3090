<?php

namespace Tests\Hidden;

use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class CatalogueHiddenTest extends TestCase
{
    use RefreshDatabase;

    private function seedCatalogue(): void
    {
        DB::table('categories')->insert([
            ['id' => 1, 'name' => 'Livres', 'slug' => 'livres'],
            ['id' => 2, 'name' => 'Jeux', 'slug' => 'jeux'],
        ]);
        $rows = [
            // id, cat, name, price, active, created
            [1, 1, 'Dune', 1250, true, '2026-01-05'],
            [2, 1, 'Fondation', 990, true, '2026-01-03'],
            [3, 2, 'Echecs en bois', 4500, true, '2026-01-01'],
            [4, 2, 'Puzzle 1000 pièces', 1990, true, '2026-01-04'],
            [5, null, 'Carte cadeau', 2000, true, '2026-01-02'],
            [6, 1, 'Livre retiré', 500, false, '2026-01-06'],
            [7, 2, 'Mini jeu à jouer', 990, true, '2026-01-07'],
            [8, 1, 'Le Petit Prince', 805, true, '2026-01-08'],
        ];
        foreach ($rows as [$id, $cat, $name, $price, $active, $created]) {
            DB::table('products')->insert(['id' => $id, 'category_id' => $cat, 'name' => $name, 'price_cents' => $price,
                'is_active' => $active, 'created_at' => $created, 'updated_at' => $created]);
        }
    }

    private function ids(string $qs = ''): array
    {
        return collect($this->getJson('/api/products'.$qs)->assertOk()->json('data'))->pluck('id')->all();
    }

    public function test_resource_shape_and_default_sort(): void
    {
        $this->seedCatalogue();
        $r = $this->getJson('/api/products')->assertOk();
        $r->assertJsonPath('data.0', ['id' => 5, 'name' => 'Carte cadeau', 'price' => '20.00', 'category' => null]);
        $r->assertJsonPath('data.1', ['id' => 1, 'name' => 'Dune', 'price' => '12.50', 'category' => 'livres']);
        $this->assertSame([5, 1, 3, 2, 8, 7, 4], $this->ids());
        $r->assertJsonPath('meta.total', 7)->assertJsonPath('meta.per_page', 15)
            ->assertJsonPath('meta.current_page', 1)->assertJsonPath('meta.last_page', 1);
        $this->assertArrayHasKey('links', $r->json());
        $r->assertJsonPath('data.2.price', '45.00');
        $r->assertJsonPath('data.4.price', '8.05');
        $r->assertJsonPath('data.5', ['id' => 7, 'name' => 'Mini jeu à jouer', 'price' => '9.90', 'category' => 'jeux']);
    }

    public function test_sorts(): void
    {
        $this->seedCatalogue();
        $this->assertSame([8, 2, 7, 1, 4, 5, 3], $this->ids('?sort=price'));
        $this->assertSame([3, 5, 4, 1, 2, 7, 8], $this->ids('?sort=-price'));
        $this->assertSame([3, 5, 2, 4, 1, 7, 8], $this->ids('?sort=created_at'));
        $this->assertSame([8, 7, 1, 4, 2, 5, 3], $this->ids('?sort=-created_at'));
        $this->assertSame([4, 7, 8, 2, 3, 1, 5], $this->ids('?sort=-name'));
        $this->getJson('/api/products?sort=password')->assertStatus(422)->assertJsonValidationErrors('sort');
        $this->getJson('/api/products?sort=-is_active')->assertStatus(422)->assertJsonValidationErrors('sort');
    }

    public function test_filters(): void
    {
        $this->seedCatalogue();
        $this->assertSame([1, 2, 8], $this->ids('?category=livres'));
        $this->assertSame([], $this->ids('?category=inconnue'));
        $this->assertSame([5, 1, 4], $this->ids('?min_price=12.5&max_price=20'));
        $this->assertSame([2, 8, 7], $this->ids('?max_price=9.9'));
        $this->assertSame([4, 7, 8, 3, 1, 5], $this->ids('?q=e&sort=-name'));
        $this->assertSame([8], $this->ids('?q=pEtIt'));
        $this->assertSame([7], $this->ids('?q=JOUER'));
        $this->assertSame([2], $this->ids('?category=livres&min_price=9&max_price=10'));
        $this->getJson('/api/products?min_price=abc')->assertStatus(422)->assertJsonValidationErrors('min_price');
        $this->getJson('/api/products?max_price=-1')->assertStatus(422)->assertJsonValidationErrors('max_price');
    }

    public function test_pagination(): void
    {
        $this->seedCatalogue();
        $r = $this->getJson('/api/products?per_page=3&page=2&category=livres&sort=price')->assertOk();
        $this->assertSame([], collect($r->json('data'))->pluck('id')->all());
        $r = $this->getJson('/api/products?per_page=2&sort=price&category=livres')->assertOk();
        $this->assertSame([8, 2], collect($r->json('data'))->pluck('id')->all());
        $r->assertJsonPath('meta.last_page', 2)->assertJsonPath('meta.total', 3)->assertJsonPath('meta.per_page', 2);
        $next = $r->json('links.next');
        $this->assertNotNull($next);
        $this->assertStringContainsString('category=livres', $next);
        $this->assertStringContainsString('sort=price', $next);
        $this->assertStringContainsString('page=2', $next);
        $this->assertSame([1], $this->ids('?per_page=2&sort=price&category=livres&page=2'));
        $this->getJson('/api/products?per_page=0')->assertStatus(422)->assertJsonValidationErrors('per_page');
    }

    public function test_per_page_is_capped(): void
    {
        DB::table('products')->insert(array_map(fn ($i) => ['name' => sprintf('P%03d', $i), 'price_cents' => $i,
            'is_active' => true, 'created_at' => now(), 'updated_at' => now()], range(1, 60)));
        $r = $this->getJson('/api/products?per_page=500')->assertOk();
        $r->assertJsonPath('meta.per_page', 50)->assertJsonCount(50, 'data')->assertJsonPath('meta.last_page', 2);
        $this->getJson('/api/products')->assertJsonCount(15, 'data');
    }

    public function test_query_count(): void
    {
        $this->seedCatalogue();
        DB::flushQueryLog();
        DB::enableQueryLog();
        $this->getJson('/api/products?per_page=50')->assertOk();
        $n = count(DB::getQueryLog());
        DB::disableQueryLog();
        $this->assertLessThanOrEqual(3, $n);
    }

    public function test_resource_class_exists(): void
    {
        $this->assertTrue(is_subclass_of(\App\Http\Resources\ProductResource::class, \Illuminate\Http\Resources\Json\JsonResource::class));
    }
}
