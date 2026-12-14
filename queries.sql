-- =============================================================================
-- queries.sql - Requetes SQL utilisees dans le pipeline Bookworld
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Decouverte de la base : lister les tables disponibles
-- -----------------------------------------------------------------------------
SELECT name FROM sqlite_master WHERE type='table';

-- -----------------------------------------------------------------------------
-- 2. Extraction des tables de reference
-- -----------------------------------------------------------------------------
SELECT * FROM channels;
SELECT * FROM countries;
SELECT * FROM category_rules;

-- -----------------------------------------------------------------------------
-- 3. Requete avec filtre : pays actifs de la zone Europe
-- -----------------------------------------------------------------------------
SELECT country_code, country_name, currency_code, vat_rate
FROM countries
WHERE region = 'Europe' AND is_active = 1;

-- -----------------------------------------------------------------------------
-- 4. Requete avec filtre : categories strategiques uniquement
-- -----------------------------------------------------------------------------
SELECT category_name, margin_rate, strategic_flag
FROM category_rules
WHERE strategic_flag = 1;

-- -----------------------------------------------------------------------------
-- 5. Correction referentielle : ajout des Pays-Bas si absents
-- -----------------------------------------------------------------------------
INSERT OR IGNORE INTO countries (country_code, country_name, currency_code, vat_rate, region, is_active)
VALUES ('NL', 'Netherlands', 'EUR', 21.0, 'Europe', 1);

-- -----------------------------------------------------------------------------
-- 6. Requete d'enrichissement (documentaire) : jointure commandes + pays + canaux
--    Equivalent SQL des merge() Pandas utilises dans le notebook.
--    Note : la table "orders" n'existe pas dans la base SQLite (les commandes
--    sont dans le CSV charge via Pandas), cette requete illustre ce que
--    donnerait l'enrichissement si tout etait dans la base.
-- -----------------------------------------------------------------------------
-- SELECT
--     o.*,
--     c.country_name, c.currency_code, c.vat_rate, c.region,
--     ch.channel_name, ch.acquisition_cost_gbp, ch.channel_group
-- FROM orders o
-- LEFT JOIN countries c ON o.country_code = c.country_code
-- LEFT JOIN channels ch ON o.channel_code = ch.channel_code;

-- -----------------------------------------------------------------------------
-- 7. Requete d'enrichissement (executable) : jointure livres scrapes + categories
--    Croise les 1000 livres scrapes avec les regles de marge par categorie.
-- -----------------------------------------------------------------------------
SELECT
    b.title, b.price, b.category, b.rating,
    cr.margin_rate, cr.strategic_flag
FROM books_scraped b
LEFT JOIN category_rules cr ON b.category = cr.category_name;
