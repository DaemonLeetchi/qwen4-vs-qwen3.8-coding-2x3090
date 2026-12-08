<?php

namespace App\Support;

use InvalidArgumentException;

/**
 * Validation et formatage des IBAN pour les pays gérés par l'application.
 */
final class Iban
{
    /** Longueur attendue de l'IBAN (sans espaces) pour chaque pays géré. */
    public const LENGTHS = ['BE' => 16, 'DE' => 22, 'ES' => 24, 'FR' => 27, 'IT' => 27, 'NL' => 18];

    /**
     * Retire tous les espaces et met en majuscules.
     *
     * @throws InvalidArgumentException si la chaîne contient autre chose que des lettres, des chiffres et des espaces.
     */
    public static function normalize(string $iban): string
    {
        if (preg_match('/[^A-Za-z0-9 ]/', $iban)) {
            throw new InvalidArgumentException('Caractère interdit dans un IBAN.');
        }

        return strtoupper(str_replace(' ', '', $iban));
    }

    /**
     * Vrai si l'IBAN (espaces et minuscules acceptés) est valide : pays géré, longueur exacte
     * pour ce pays, deux chiffres de contrôle, et clé modulo 97 égale à 1.
     * Ne lève jamais d'exception : toute entrée incorrecte renvoie false.
     */
    public static function isValid(string $iban): bool
    {
        try {
            $iban = self::normalize($iban);
        } catch (InvalidArgumentException) {
            return false;
        }
        if (! preg_match('/^([A-Z]{2})[0-9]{2}[A-Z0-9]+$/', $iban, $m)) {
            return false;
        }
        $country = $m[1];
        if (! isset(self::LENGTHS[$country]) || strlen($iban) !== self::LENGTHS[$country]) {
            return false;
        }

        return self::mod97(substr($iban, 4).substr($iban, 0, 4)) === 1;
    }

    /**
     * Format d'affichage : groupes de 4 caractères séparés par un espace, le dernier groupe pouvant être plus court.
     * Exemple : "fr7630006000011234567890189" → "FR76 3000 6000 0112 3456 7890 189".
     *
     * @throws InvalidArgumentException si l'IBAN n'est pas valide.
     */
    public static function format(string $iban): string
    {
        if (! self::isValid($iban)) {
            throw new InvalidArgumentException('IBAN invalide.');
        }

        $n = self::normalize($iban);

        return implode(' ', str_split(substr($n, 0, strlen($n) - strlen($n) % 4), 4));
    }

    private static function mod97(string $s): int
    {
        $digits = '';
        foreach (str_split($s) as $c) {
            $digits .= ctype_alpha($c) ? (string) (ord($c) - 55) : $c;
        }
        $rest = 0;
        foreach (str_split($digits, 7) as $chunk) {
            $rest = (int) (($rest.$chunk) % 97);
        }

        return $rest;
    }
}
