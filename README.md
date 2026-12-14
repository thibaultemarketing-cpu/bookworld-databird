# Projet Bookworld - Pipeline ETL & Analyse de donnees

Projet de formation Data Analyst : construction d'un pipeline ETL complet pour analyser les ventes de la librairie en ligne Bookworld.

## Objectif

Collecter, nettoyer, enrichir et agreger les donnees de ventes provenant de plusieurs sources, puis les exposer via une API REST.

## Sources de donnees

| Source | Description | Format |
|---|---|---|
| `base_de_donnees_bookworld.csv` | 240 commandes de ventes | CSV |
| `bookworld_reference.db` | Tables de reference (pays, canaux, categories) | SQLite |
| `books_scraped.csv` | 1000 livres scrapes depuis books.toscrape.com | CSV |
| API Frankfurter | Taux de change GBP → EUR | REST API |

## Fichiers du projet

| Fichier | Role |
|---|---|
| `pipeline.py` | Pipeline ETL complet (executable) |
| `Notebook.ipynb` | Notebook d'analyse interactive (exploration + visualisations) |
| `Scrapper.ipynb` | Scraping des 1000 livres depuis books.toscrape.com |
| `Frankfurter-API.ipynb` | Exploration de l'API de taux de change |
| `queries.sql` | Requetes SQL d'extraction et d'enrichissement |
| `schema_final.sql` | Schema de la base de donnees finale |
| `api.py` | API REST pour exposer les donnees |
| `Test-API.ipynb` | Tests automatises de l'API |
| `bookworld_final.db` | Base de donnees finale (generee par le pipeline) |

## Installation

### Pre-requis

- Python 3.9+
- pip

### Installer les dependances

```bash
pip install pandas requests flask beautifulsoup4
```

## Utilisation

### 1. Lancer le pipeline

```bash
cd /chemin/vers/PROJET-BOOKWORLD
python pipeline.py
```

Le pipeline execute les etapes suivantes :
1. Charge le CSV de ventes, les tables SQLite et les donnees scrapees
2. Corrige le referentiel (ajout des Pays-Bas)
3. Effectue un controle qualite (doublons, valeurs manquantes, integrite referentielle)
4. Enrichit les commandes avec les donnees du scraping, des pays, des canaux et des categories
5. Calcule 7 indicateurs financiers en GBP (CA brut, remise, CA net, TVA, TTC, marge, cout d'acquisition)
6. Convertit en EUR via l'API Frankfurter
7. Produit l'agregation `sales_by_country`
8. Genere la base finale `bookworld_final.db` (sans donnees personnelles - RGPD)

### 2. Lancer l'API

```bash
python api.py
```

L'API demarre sur `http://localhost:5000`.

### 3. Utiliser l'API

| Endpoint | Methode | Token | Description |
|---|---|---|---|
| `/health` | GET | Non | Verifie que l'API fonctionne |
| `/sales-by-country` | GET | Oui | Renvoie l'agregation des ventes par pays |

#### Authentification

L'API utilise une authentification par token Bearer. Ajoutez le header suivant a vos requetes :

```
Authorization: Bearer bookworld-secret-2025
```

#### Exemples

```bash
# Verifier le statut
curl http://localhost:5000/health

# Recuperer les ventes par pays
curl -H "Authorization: Bearer bookworld-secret-2025" http://localhost:5000/sales-by-country
```

## RGPD

Les colonnes `customer_first_name` et `customer_last_name` sont presentes dans le CSV source mais **supprimees** de la base finale `bookworld_final.db`. Cette decision respecte le principe de minimisation des donnees (Article 5.1.c du RGPD) : les noms des clients ne sont pas necessaires a l'analyse des ventes.

## Structure de la base finale

La base `bookworld_final.db` contient 2 tables :

- **`orders_enriched`** (240 lignes, 38 colonnes) : commandes enrichies avec prix, pays, canal, categorie, calculs GBP et EUR
- **`sales_by_country`** (8 lignes, 6 colonnes) : agregation par pays (orders, quantity, revenue GBP/EUR)

Le schema complet est defini dans `schema_final.sql`.

## Requetes SQL

Le fichier `queries.sql` contient :
- Requetes d'extraction des tables de reference
- Requetes avec filtre (`WHERE`) : pays actifs en Europe, categories strategiques
- Requete d'enrichissement avec `LEFT JOIN` : livres scrapes croises avec les regles de categorie
- Requete documentaire illustrant la jointure commandes + pays + canaux

## Limites connues

- 161 commandes (67%) n'ont pas de taux de marge car leur categorie n'existe pas dans `category_rules`
- Le taux de change est recupere au moment de l'execution (pas de taux historique par date de commande)
- L'API utilise un token en dur (en production, utiliser des variables d'environnement)
- Le serveur Flask est un serveur de developpement (en production, utiliser gunicorn ou equivalent)
