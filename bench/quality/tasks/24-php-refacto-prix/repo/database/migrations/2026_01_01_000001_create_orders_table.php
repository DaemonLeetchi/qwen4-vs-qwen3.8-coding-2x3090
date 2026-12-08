<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('orders', function (Blueprint $table) {
            $table->id();
            $table->json('lines');
            $table->string('coupon')->nullable();
            $table->unsignedInteger('subtotal_cents')->nullable();
            $table->unsignedInteger('discount_cents')->nullable();
            $table->unsignedInteger('vat_cents')->nullable();
            $table->unsignedInteger('total_cents')->nullable();
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('orders');
    }
};
