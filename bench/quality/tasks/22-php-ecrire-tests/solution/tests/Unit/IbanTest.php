<?php

namespace Tests\Unit;

use App\Support\Iban;
use InvalidArgumentException;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class IbanTest extends TestCase
{
    public static function validIbans(): array
    {
        return [
            'FR' => ['FR7630006000011234567890189'],
            'DE' => ['DE89370400440532013000'],
            'BE' => ['BE68539007547034'],
            'ES' => ['ES9121000418450200051332'],
            'IT' => ['IT60X0542811101000000123456'],
            'NL' => ['NL91ABNA0417164300'],
        ];
    }

    #[DataProvider('validIbans')]
    public function test_valid(string $iban): void
    {
        $this->assertTrue(Iban::isValid($iban));
    }

    public function test_valid_with_spaces_and_lowercase(): void
    {
        $this->assertTrue(Iban::isValid('fr76 3000 6000 0112 3456 7890 189'));
        $this->assertTrue(Iban::isValid(' FR76 3000 6000 0112 3456 7890 189 '));
    }

    public function test_bad_checksum(): void
    {
        $this->assertFalse(Iban::isValid('FR7630006000011234567890188'));
        $this->assertFalse(Iban::isValid('DE89370400440532013001'));
    }

    public function test_bad_length(): void
    {
        $this->assertFalse(Iban::isValid('FR763000600001123456789018'));
        $this->assertFalse(Iban::isValid('FR76300060000112345678901891'));
    }

    public function test_unknown_country(): void
    {
        $this->assertFalse(Iban::isValid('GB82WEST12345698765432'));
    }

    public function test_invalid_characters_and_garbage(): void
    {
        $this->assertFalse(Iban::isValid('FR76-3000-6000-0112-3456-7890-189'));
        $this->assertFalse(Iban::isValid(''));
        $this->assertFalse(Iban::isValid('FRXX30006000011234567890189'));
    }

    public function test_normalize(): void
    {
        $this->assertSame('FR7630006000011234567890189', Iban::normalize('fr76 3000 6000 0112 3456 7890 189'));
    }

    public function test_normalize_rejects_symbols(): void
    {
        $this->expectException(InvalidArgumentException::class);
        Iban::normalize('FR76-3000');
    }

    public function test_format(): void
    {
        $this->assertSame('FR76 3000 6000 0112 3456 7890 189', Iban::format('fr7630006000011234567890189'));
        $this->assertSame('BE68 5390 0754 7034', Iban::format('BE68539007547034'));
        $this->assertSame('DE89 3704 0044 0532 0130 00', Iban::format('DE89370400440532013000'));
    }

    public function test_format_rejects_invalid(): void
    {
        $this->expectException(InvalidArgumentException::class);
        Iban::format('FR7630006000011234567890188');
    }
}
