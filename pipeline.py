"""
pipeline.py - Pipeline ETL Bookworld
Collecte, nettoie, enrichit et agrege les donnees de ventes Bookworld.

Sources :
    - base_de_donnees_bookworld.csv : commandes brutes
    - bookworld_reference.db : tables de reference SQLite (channels, countries, category_rules)
    - books_scraped.csv : donnees scrapees depuis books.toscrape.com
    - API Frankfurter : taux de change GBP -> EUR

Usage :
    python pipeline.py
"""

import sqlite3
import os
import pandas as pd
import requests


# =============================================================================
# 1. Chargement des sources
# =============================================================================

def charger_references_sqlite(db_path="bookworld_reference.db"):
    """Charge les tables de reference depuis SQLite et corrige le referentiel."""
    connexion = sqlite3.connect(db_path)

    # Lister les tables
    tables = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table';", connexion)
    print("Tables disponibles :", tables["name"].tolist())

    # Charger les tables
    df_channels = pd.read_sql("SELECT * FROM channels", connexion)
    df_countries = pd.read_sql("SELECT * FROM countries", connexion)
    df_categories = pd.read_sql("SELECT * FROM category_rules", connexion)

    # Correction referentielle : ajouter NL si absent
    connexion.execute("""
        INSERT OR IGNORE INTO countries (country_code, country_name, currency_code, vat_rate, region, is_active)
        VALUES ('NL', 'Netherlands', 'EUR', 21.0, 'Europe', 1)
    """)
    connexion.commit()
    df_countries = pd.read_sql("SELECT * FROM countries", connexion)

    connexion.close()

    print(f"  Channels : {len(df_channels)} lignes")
    print(f"  Countries : {len(df_countries)} lignes")
    print(f"  Category rules : {len(df_categories)} lignes")

    return df_channels, df_countries, df_categories


def charger_csv(csv_path="base_de_donnees_bookworld.csv"):
    """Charge le CSV de commandes brutes."""
    df = pd.read_csv(csv_path)
    df["order_date"] = pd.to_datetime(df["order_date"])
    print(f"CSV charge : {df.shape[0]} lignes, {df.shape[1]} colonnes")
    return df


def charger_scraping(csv_path="books_scraped.csv"):
    """Charge les donnees scrapees depuis le CSV."""
    df = pd.read_csv(csv_path)
    print(f"Scraping charge : {len(df)} livres, {len(df.columns)} colonnes")
    return df


# =============================================================================
# 2. Controle qualite
# =============================================================================

def controle_qualite(df, df_countries, df_channels, df_scraped):
    """Effectue les controles qualite sur le CSV de commandes."""
    print("\n=== CONTROLE QUALITE ===")

    # Valeurs manquantes
    nb_nan = df.isna().sum().sum()
    print(f"Valeurs manquantes : {nb_nan}")

    # Doublons
    print(f"Doublons complets : {df.duplicated().sum()}")
    print(f"order_id en double : {df['order_id'].duplicated().sum()}")

    # Integrite referentielle
    pays_inconnus = set(df["country_code"]) - set(df_countries["country_code"])
    print(f"Pays inconnus : {pays_inconnus if pays_inconnus else 'Aucun'}")

    canaux_inconnus = set(df["channel_code"]) - set(df_channels["channel_code"])
    print(f"Canaux inconnus : {canaux_inconnus if canaux_inconnus else 'Aucun'}")

    # Correspondance titres
    sans_correspondance = set(df["book_name"]) - set(df_scraped["title"])
    print(f"Titres sans correspondance : {len(sans_correspondance)}")

    print("=== FIN CONTROLE ===\n")


# =============================================================================
# 3. Enrichissement
# =============================================================================

def enrichir(df, df_scraped, df_countries, df_channels, df_categories):
    """Enrichit les commandes avec les donnees du scraping et des referentiels."""

    # Merge 1 : Scraping (prix, categorie, note, description, upc)
    colonnes_utiles = ["title", "price", "rating", "category", "description", "upc"]
    df_enrichi = df.merge(
        df_scraped[colonnes_utiles],
        left_on="book_name",
        right_on="title",
        how="left"
    ).drop(columns=["title"])

    # Merge 2 : Pays
    df_enrichi = df_enrichi.merge(
        df_countries[["country_code", "country_name", "currency_code", "vat_rate", "region"]],
        on="country_code",
        how="left"
    )

    # Merge 3 : Canaux
    df_enrichi = df_enrichi.merge(
        df_channels[["channel_code", "channel_name", "acquisition_cost_gbp", "channel_group"]],
        on="channel_code",
        how="left"
    )

    # Merge 4 : Categories
    df_enrichi = df_enrichi.merge(
        df_categories[["category_name", "margin_rate", "strategic_flag"]],
        left_on="category",
        right_on="category_name",
        how="left"
    ).drop(columns=["category_name"])

    print(f"Apres enrichissement : {df_enrichi.shape[0]} lignes, {df_enrichi.shape[1]} colonnes")
    return df_enrichi


# =============================================================================
# 4. Colonnes de calcul (GBP)
# =============================================================================

def calculer_colonnes_gbp(df):
    """Ajoute les colonnes de calcul financier en GBP."""
    df["ca_brut_gbp"] = df["price"] * df["quantity"]
    df["montant_remise_gbp"] = df["ca_brut_gbp"] * df["discount_rate"]
    df["ca_net_gbp"] = df["ca_brut_gbp"] - df["montant_remise_gbp"]
    df["montant_tva_gbp"] = df["ca_net_gbp"] * (df["vat_rate"] / 100)
    df["total_ttc_gbp"] = df["ca_net_gbp"] + df["montant_tva_gbp"]
    df["marge_gbp"] = df["ca_net_gbp"] * df["margin_rate"]
    df["cout_acquisition_total_gbp"] = df["acquisition_cost_gbp"] * df["quantity"]

    print(f"7 colonnes GBP ajoutees")
    return df


# =============================================================================
# 5. Conversion GBP -> EUR (API Frankfurter)
# =============================================================================

def convertir_gbp_eur(df):
    """Recupere le taux GBP/EUR via l'API Frankfurter et convertit les colonnes."""
    response = requests.get("https://api.frankfurter.dev/v2/rate/gbp/eur")
    data = response.json()
    taux = data["rate"]
    print(f"Taux du {data['date']} : 1 GBP = {taux} EUR")

    colonnes_gbp = ["price", "ca_brut_gbp", "montant_remise_gbp", "ca_net_gbp",
                     "montant_tva_gbp", "total_ttc_gbp", "marge_gbp",
                     "cout_acquisition_total_gbp", "acquisition_cost_gbp"]

    for col in colonnes_gbp:
        nom_eur = col.replace("_gbp", "_eur") if "_gbp" in col else col + "_eur"
        df[nom_eur] = (df[col] * taux).round(2)

    print(f"9 colonnes EUR ajoutees")
    return df


# =============================================================================
# 6. Agregation sales_by_country
# =============================================================================

def agreger_par_pays(df):
    """Produit la table sales_by_country demandee par l'enonce."""
    sales_by_country = df.groupby(["country_code", "country_name"]).agg(
        total_orders=("order_id", "count"),
        total_quantity=("quantity", "sum"),
        total_revenue_gbp=("ca_net_gbp", "sum"),
        total_revenue_eur=("ca_net_eur", "sum")
    ).reset_index()

    sales_by_country["total_revenue_gbp"] = sales_by_country["total_revenue_gbp"].round(2)
    sales_by_country["total_revenue_eur"] = sales_by_country["total_revenue_eur"].round(2)
    sales_by_country = sales_by_country.sort_values("total_revenue_eur", ascending=False)

    return sales_by_country


# =============================================================================
# 7. Creation de la base finale (RGPD)
# =============================================================================

def creer_base_finale(df_enrichi, sales_by_country, db_path="bookworld_final.db"):
    """Cree la base SQLite finale en supprimant les donnees personnelles (RGPD)."""

    # Supprimer les colonnes personnelles (RGPD - minimisation des donnees)
    colonnes_rgpd = ["customer_first_name", "customer_last_name"]
    df_final = df_enrichi.drop(columns=colonnes_rgpd)
    print(f"RGPD : {len(colonnes_rgpd)} colonnes personnelles supprimees")

    # Supprimer l'ancienne base si elle existe
    if os.path.exists(db_path):
        os.remove(db_path)

    # Creer la base depuis schema_final.sql
    with open("schema_final.sql", "r") as f:
        schema_sql = f.read()

    conn = sqlite3.connect(db_path)
    conn.executescript(schema_sql)

    # Inserer les donnees
    df_final.to_sql("orders_enriched", conn, if_exists="replace", index=False)
    print(f"  orders_enriched : {len(df_final)} lignes")

    sales_by_country.to_sql("sales_by_country", conn, if_exists="replace", index=False)
    print(f"  sales_by_country : {len(sales_by_country)} lignes")

    conn.close()
    print(f"Base finale creee : {db_path}")


# =============================================================================
# Point d'entree
# =============================================================================

def main():
    print("=" * 60)
    print("  PIPELINE BOOKWORLD")
    print("=" * 60)

    # 1. Chargement
    print("\n--- 1. Chargement des sources ---")
    df_channels, df_countries, df_categories = charger_references_sqlite()
    bookworld_csv = charger_csv()
    df_scraped = charger_scraping()

    # 2. Controle qualite
    print("\n--- 2. Controle qualite ---")
    controle_qualite(bookworld_csv, df_countries, df_channels, df_scraped)

    # 3. Enrichissement
    print("--- 3. Enrichissement ---")
    df_enrichi = enrichir(bookworld_csv, df_scraped, df_countries, df_channels, df_categories)

    # 4. Calculs GBP
    print("\n--- 4. Colonnes de calcul (GBP) ---")
    df_enrichi = calculer_colonnes_gbp(df_enrichi)

    # 5. Conversion EUR
    print("\n--- 5. Conversion GBP -> EUR ---")
    df_enrichi = convertir_gbp_eur(df_enrichi)

    # 6. Verification
    print(f"\n--- 6. Dataset final ---")
    print(f"  {df_enrichi.shape[0]} lignes, {df_enrichi.shape[1]} colonnes")
    nan_total = df_enrichi.isna().sum().sum()
    if nan_total > 0:
        print(f"  {nan_total} valeurs manquantes :")
        for col, count in df_enrichi.isna().sum()[df_enrichi.isna().sum() > 0].items():
            print(f"    - {col}: {count}")

    # 7. Agregation
    print("\n--- 7. Agregation sales_by_country ---")
    sales_by_country = agreger_par_pays(df_enrichi)
    print(sales_by_country.to_string(index=False))

    # 8. Base finale (RGPD)
    print("\n--- 8. Creation de la base finale (RGPD) ---")
    creer_base_finale(df_enrichi, sales_by_country)

    # 9. Resume
    print("\n" + "=" * 60)
    print("  PIPELINE TERMINE")
    print(f"  Dataset enrichi : {df_enrichi.shape[0]} lignes, {df_enrichi.shape[1]} colonnes")
    print(f"  Agregation : {len(sales_by_country)} pays")
    print(f"  Base finale : bookworld_final.db")
    print("=" * 60)


if __name__ == "__main__":
    main()
