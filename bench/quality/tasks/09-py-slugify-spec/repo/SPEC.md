# Spécification : `slugify(text, max_length=None) -> str`

Transforme un titre en identifiant d'URL.

## Règles
1. Le résultat ne contient que des caractères `a-z`, `0-9` et `-`.
2. Tout est mis en minuscules.
3. Les lettres accentuées perdent leur accent (`é → e`, `à → a`, `ç → c`, `Â → a`, etc.).
4. Ligatures et lettres spéciales : `œ → oe`, `æ → ae`, `ß → ss`, `ø → o`, `ł → l`, `đ → d` (et leurs majuscules).
5. Toute suite d'un ou plusieurs caractères qui ne sont ni lettre ni chiffre (espaces, ponctuation, apostrophes, symboles…) devient **un seul** `-`.
6. Pas de `-` au début ni à la fin.
7. Un texte sans aucun caractère alphanumérique donne `""`.
8. `max_length` (si fourni, entier ≥ 1) : le résultat fait au plus `max_length` caractères.
   - On coupe à la frontière d'un mot (un « mot » = segment entre deux `-`) : on garde le plus grand nombre de mots entiers qui tiennent.
   - Si même le premier mot est trop long, on le tronque brutalement à `max_length` caractères.
   - Le résultat ne se termine jamais par `-`.

## Exemples
| Entrée | max_length | Sortie |
|---|---|---|
| `"Hello World"` | | `"hello-world"` |
| `"  L'été à Paris  "` | | `"l-ete-a-paris"` |
| `"Cœur & Âme"` | | `"coeur-ame"` |
| `"Straße 42"` | | `"strasse-42"` |
| `"C'est---génial!!!"` | | `"c-est-genial"` |
| `"Ærøskøbing"` | | `"aeroskobing"` |
| `"!!!"` | | `""` |
| `"le petit chat noir"` | 12 | `"le-petit"` |
| `"le petit chat noir"` | 13 | `"le-petit-chat"` |
| `"anticonstitutionnellement"` | 5 | `"antic"` |
