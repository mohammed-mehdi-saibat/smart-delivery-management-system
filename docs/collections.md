# Consultation des listes

Les routes GET ci-dessous renvoient la même structure. Voir aussi le
[contrat des colis](colis.md).

```http
GET /zones?page=1&page_size=2&sort_by=nom&order=asc
```

```json
{
  "items": [
    {"id": 3, "nom": "Centre", "code_postal": "00123"},
    {"id": 7, "nom": "Nord", "code_postal": "00456"}
  ],
  "page": 1,
  "page_size": 2,
  "total": 5
}
```

- `items` contient uniquement la page demandée. Une page au-delà des résultats renvoie une liste vide.
- `page` commence à 1. La taille `page_size` vaut 20 par défaut et accepte de 1 à 100 éléments.
- `total` compte tous les résultats après filtrage, avant pagination.
- Le tri par défaut suit `id` croissant. Les valeurs acceptées pour `order` sont `asc` et `desc`. En cas d’égalité, les identifiants sont triés par ordre croissant.

| Route | Champs de tri (`sort_by`) | Recherche (`q`) | Filtre |
| --- | --- | --- | --- |
| `/zones` | id, nom, code_postal | — | — |
| `/clients-expediteurs` | id, nom, prenom | nom, prenom, telephone, email | — |
| `/destinataires` | id, nom, prenom | — | — |
| `/livreurs` | id, nom, prenom, id_zone | nom, prenom, telephone, vehicule | id_zone |
| `/colis` | id, date_creation, poids, priorite, statut, ville_destination | — | statut, priorite, ville_destination, id_zone |
| `/colis/{colis_id}/historique` | date_changement puis id, ordre croissant fixe | — | — |
| `/livreurs/{livreur_id}/colis` | priorite, id, date_creation | — | priorite, id_zone |
| `/clients-expediteurs/{client_expediteur_id}/colis` | mêmes champs que /colis | — | statut, priorite, ville_destination, id_zone |

La liste du livreur utilise par défaut `sort_by=priorite&order=desc`, puis
l’identifiant croissant à priorité égale. La liste de l’expéditeur inclut les
colis en cours et livrés. Chaque total ne compte que les colis du titulaire
sélectionné qui correspondent aux filtres.

Pour les colis, les filtres se cumulent et la ville doit correspondre exactement.
Le tri par priorité décroissante renvoie haute, normale puis basse. Pour
l’historique, utiliser uniquement `page` et `page_size` (seul `order=asc` est admis).

La recherche vérifie si au moins un des champs contient le texte demandé, sans
tenir compte de la casse. Les caractères `%` et `_` sont traités littéralement.
Sur `/livreurs`, la recherche et le filtre de zone se cumulent.

```http
GET /livreurs?id_zone=3&q=fourgon&sort_by=nom
```

Une valeur de tri ou de pagination invalide renvoie HTTP 422.
