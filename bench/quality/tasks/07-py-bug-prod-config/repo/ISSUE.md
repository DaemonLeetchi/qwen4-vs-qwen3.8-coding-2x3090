# [PROD] Des requêtes partent avec l'en-tête d'un autre client

**Gravité :** critique (fuite entre clients)

Depuis la mise en production du multi-tenant, le client **B** reçoit parfois des réponses destinées au client **A**.
Les logs de la passerelle montrent que des requêtes créées pour B portent l'en-tête `X-Tenant: A`,
et que certaines portent même un en-tête `X-Debug` que seul le client C active.

```
2025-03-02T10:14:07Z gw req=8812 tenant_expected=B header.X-Tenant=C header.X-Debug=1
2025-03-02T10:14:07Z gw req=8813 tenant_expected=A header.X-Tenant=C header.X-Debug=1
```

Le problème disparaît après un redémarrage, puis revient au bout de quelques minutes.
Les clients sont créés par `app.client.build_client`. Le timeout par défaut semble aussi changer de valeur :
un client créé sans surcharge obtient parfois `retry.max_attempts = 10` au lieu de 3.
