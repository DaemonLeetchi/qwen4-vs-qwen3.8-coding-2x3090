<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Event extends Model
{
    protected $fillable = ['title', 'capacity', 'starts_at'];

    protected function casts(): array
    {
        return ['starts_at' => 'datetime', 'capacity' => 'integer'];
    }

    public function registrations(): HasMany
    {
        return $this->hasMany(Registration::class);
    }
}
