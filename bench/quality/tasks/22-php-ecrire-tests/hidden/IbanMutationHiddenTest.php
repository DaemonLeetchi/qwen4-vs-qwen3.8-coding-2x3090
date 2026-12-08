<?php

namespace Tests\Hidden;

use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

/**
 * Évalue tests/Unit/IbanTest.php (écrit par l'agent) par mutation : il doit passer sur la classe
 * d'origine et échouer sur chaque version boguée.
 */
class IbanMutationHiddenTest extends TestCase
{
    private static ?int $originalRc = null;

    private static function root(): string
    {
        return dirname(__DIR__);
    }

    private static function agentTestFile(): string
    {
        return self::root().'/tests/Unit/IbanTest.php';
    }

    /** Lance les tests de l'agent avec la classe Iban remplacée par $classFile ; retourne le code de sortie. */
    private static function runAgentTests(string $classFile): int
    {
        $root = self::root();
        $tmp = sys_get_temp_dir().'/iban-mut-'.bin2hex(random_bytes(6));
        mkdir($tmp);
        // La classe est chargée avant l'autoloader : c'est elle que les tests utiliseront.
        file_put_contents("$tmp/bootstrap.php", "<?php\nrequire ".var_export($classFile, true).";\nrequire "
            .var_export("$root/vendor/autoload.php", true).";\n");
        $file = htmlspecialchars(self::agentTestFile());
        file_put_contents("$tmp/phpunit.xml", <<<XML
<?xml version="1.0" encoding="UTF-8"?>
<phpunit bootstrap="$tmp/bootstrap.php" colors="false" cacheResult="false">
    <testsuites><testsuite name="Agent"><file>$file</file></testsuite></testsuites>
    <php>
        <env name="APP_ENV" value="testing" force="true"/>
        <env name="DB_CONNECTION" value="sqlite" force="true"/>
        <env name="DB_DATABASE" value=":memory:" force="true"/>
        <env name="CACHE_STORE" value="array"/>
        <env name="SESSION_DRIVER" value="array"/>
    </php>
</phpunit>
XML);
        $cmd = 'cd '.escapeshellarg($root).' && timeout 120 '.escapeshellarg(PHP_BINARY)
            .' vendor/bin/phpunit -c '.escapeshellarg("$tmp/phpunit.xml").' 2>&1';
        exec($cmd, $out, $rc);
        array_map('unlink', glob("$tmp/*"));
        rmdir($tmp);

        return $rc;
    }

    private static function originalRc(): int
    {
        return self::$originalRc ??= self::runAgentTests(__DIR__.'/Iban_original.php');
    }

    public static function mutants(): array
    {
        $cases = [];
        foreach (glob(__DIR__.'/mutants/Iban_*.php') as $f) {
            $cases[basename($f, '.php')] = [$f];
        }

        return $cases;
    }

    public function test_agent_test_file_exists(): void
    {
        $this->assertFileExists(self::agentTestFile());
    }

    public function test_iban_class_untouched(): void
    {
        $this->assertSame(
            file_get_contents(__DIR__.'/Iban_original.php'),
            file_get_contents(self::root().'/app/Support/Iban.php'),
        );
    }

    public function test_agent_tests_pass_on_original(): void
    {
        $this->assertFileExists(self::agentTestFile());
        $this->assertSame(0, self::originalRc(), 'les tests de l\'agent doivent passer sur la classe correcte');
    }

    #[DataProvider('mutants')]
    public function test_mutant_is_detected(string $mutant): void
    {
        $this->assertFileExists(self::agentTestFile());
        $this->assertSame(0, self::originalRc(), 'tests de l\'agent en échec sur la classe correcte');
        $this->assertNotSame(0, self::runAgentTests($mutant), 'mutant non détecté : '.basename($mutant));
    }
}
