# Colis et historique de livraison

Les routes utilisent PostgreSQL. Les cinq anciens exemples en mémoire ne sont
pas importés. Créer d’abord un expéditeur, un destinataire et une zone, puis
utiliser les identifiants renvoyés par ces opérations.

## Création

`POST /colis` accepte par exemple le corps suivant si les trois références existent.

```json
{
  "description": "Livres",
  "poids": "1.250",
  "ville_destination": "Safi",
  "id_client_expediteur": 1,
  "id_destinataire": 2,
  "id_zone": 3
}
```

Les six champs sont obligatoires. La priorité facultative vaut `normale` par défaut.
Les références doivent être des entiers JSON strictement positifs.
La réponse HTTP 201 et `GET /colis/{colis_id}` renvoient les onze champs suivants.

```json
{
  "id": 7,
  "description": "Livres",
  "poids": "1.250",
  "statut": "cree",
  "priorite": "normale",
  "ville_destination": "Safi",
  "id_livreur": null,
  "id_client_expediteur": 1,
  "id_destinataire": 2,
  "id_zone": 3,
  "date_creation": "2026-12-21T12:00:00Z"
}
```

Le poids est exprimé en kilogrammes. La requête accepte un nombre JSON ou une
chaîne décimale. Pour éviter les arrondis côté client, privilégier une chaîne.
La réponse utilise désormais une chaîne avec trois décimales. Les valeurs
doivent être finies et représentables en NUMERIC(10,3), entre 0.001 et
9999999.999 inclus. Une précision nécessitant un arrondi est rejetée (422).

La création du colis et celle de sa première entrée d’historique au statut
`cree` partagent une transaction. En cas d’échec, aucune des deux n’est conservée.
Les identifiants générés peuvent comporter des intervalles.

## Consultation

`GET /colis` renvoie désormais une [page](collections.md) avec `items`, `page`,
`page_size` et `total` au lieu d’un tableau brut. Exemple de filtres combinés
`GET /colis?statut=cree&priorite=normale&ville_destination=Safi&id_zone=3`.

`GET /colis/{colis_id}/historique` renvoie une page en lecture seule, par date
croissante puis par identifiant croissant. Chaque entrée comprend `id`,
`id_colis`, `statut`, `date_changement` et `commentaire` (éventuellement nul).

## Correction et suppression

- `PUT /colis/{colis_id}` exige les six champs de création et `priorite`.
- `PATCH /colis/{colis_id}` ne modifie que les champs fournis. Les valeurs
  nulles sont refusées. Un objet vide conserve le colis tel quel.
- Les deux opérations répondent 200. Elles ne modifient ni l’identifiant, ni le
  statut, ni la date de création, ni le livreur. Elles ne créent aucune entrée
  d’historique. Les champs protégés ou inconnus sont rejetés (422).
- Un colis ou une référence introuvable entraîne une réponse 404. Une zone
  incompatible avec le livreur actuel entraîne une réponse 409. Le colis et son
  affectation restent inchangés.
- `DELETE /colis/{colis_id}` répond 204 et supprime **définitivement le colis
  et tout son historique**. Les contacts, la zone et le livreur sont conservés.

## Affectation, livraison et suivi

- `PATCH /colis/{colis_id}/livreur` avec `{"id_livreur": 4}` affecte ou réaffecte
  le colis à un livreur de la même zone, sans modifier son statut ou son historique.
- `PATCH /colis/{colis_id}/statut` avec `{"id_livreur": 4, "statut": "collecte", "commentaire": "Retrait effectué"}`
  exige le livreur actuellement affecté. Le commentaire est facultatif.
  Le cycle normal retenu pour ce projet est
  `cree → collecte → en_stock → en_transit → livre`. Un changement et son
  entrée d’historique sont enregistrés dans la même transaction.
- Les deux opérations renvoient le colis (200). Répéter une affectation ou un
  statut identique, après vérification du livreur, ne produit aucune écriture.
  Un commentaire envoyé lors d’une répétition est ignoré. Une ressource absente
  entraîne une réponse 404. Une zone incompatible, une affectation absente ou
  incorrecte lors du changement de statut, un saut ou un retour en arrière
  entraînent une réponse 409.
- `GET /colis/{colis_id}/suivi` renvoie uniquement `id`, `statut` et
  `date_creation`. Les commentaires internes restent absents du suivi.

Les identifiants permettent de filtrer les listes et de vérifier l’affectation.
Cette API pédagogique ne vérifie pas l’identité de l’appelant ni ses droits.
Les routes détaillées et l’historique restent accessibles sans authentification.
