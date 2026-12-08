# [URGENT] Relances de factures envoyées au mauvais client

**Signalé par :** support client, 2 tickets cette semaine

Depuis qu'on lance les relances automatiques chaque matin (`php artisan invoices:remind`, les envois passent par la file d'attente et le worker `queue:work` tourne en continu sur le serveur), plusieurs clients nous écrivent :

1. *« Vous me relancez pour des factures qui ne sont pas les miennes. »* La société Durand a reçu la liste des factures impayées de la société Martin (numéros, montants...). C'est une **fuite de données entre clients**, priorité absolue.
2. *« Vous me relancez pour une facture dont l'échéance est aujourd'hui. »* Une facture n'est en retard qu'**à partir du lendemain** de sa date d'échéance.

Sur mon poste, en lançant la commande pour un seul client, tout semble correct.

Règle métier rappelée par la compta : une relance liste, pour **un** client, toutes ses factures non payées dont l'échéance est **strictement passée**, de la plus ancienne à la plus récente. Pas de mail si le client n'a rien en retard.
