"""
N32 schema acceptance tests.
Verifies the five measured gaps from REPORT N32:
  P0-1  IPO hub emits Article (not CollectionPage) + FinancialProduct
  P0-1  og:type=article + article:published/modified + meta[name=author] on IPO hubs
  P0-2  Person schema on /author/<slug>/ (not the About Us bytes)
  P1-3  Sitemap lastmod != epoch for ipob_ipo / ipob_stock terms
  P1-4  FinancialProduct fields: priceRange, openingDate, closingDate, lotSize
"""

import os
import re
import zipfile
import shutil
import subprocess
import pytest

PHP_EXE = shutil.which("php") or r"C:\Users\Raj K Verma\AppData\Local\Microsoft\WinGet\Packages\PHP.PHP.8.3_Microsoft.Winget.Source_8wekyb3d8bbwe\php.exe"
SEO_PHP = "wp-plugin/ipob-hubs/includes/seo.php"
AUTHOR_PHP = "wp-plugin/ipob-hubs/includes/author.php"
HUBS_PHP = "wp-plugin/ipob-hubs/ipob-hubs.php"
SCHEMA_PHP = "wp-plugin/ipob-schema/ipob-schema.php"


# ---------------------------------------------------------------------------
# File existence
# ---------------------------------------------------------------------------

def test_seo_php_exists():
    assert os.path.exists(SEO_PHP), "seo.php must exist"


def test_author_php_exists():
    assert os.path.exists(AUTHOR_PHP), "author.php must exist (P0-2)"


def test_hubs_php_includes_author():
    with open(HUBS_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "includes/author.php" in code, "ipob-hubs.php must require author.php"


def test_hubs_version_bumped():
    with open(HUBS_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "1.4.0" in code, "ipob-hubs.php version must be bumped to 1.4.0"


# ---------------------------------------------------------------------------
# P0-1: Article schema (not CollectionPage) in seo.php for IPO hubs
# ---------------------------------------------------------------------------

def test_seo_php_emits_article_for_ipo():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "'@type' => 'Article'" in code or '"@type" => "Article"' in code or "@type' => 'Article" in code, \
        "seo.php must emit Article type for IPO hubs (P0-1)"


def test_seo_php_has_date_published():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "datePublished" in code, "seo.php must emit datePublished (P0-1)"


def test_seo_php_has_date_modified():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "dateModified" in code, "seo.php must emit dateModified (P0-1)"


def test_seo_php_has_person_author():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "Person" in code, "seo.php must emit Person author type (P0-1)"
    assert "Rajesh Verma" in code, "seo.php must name the author (P0-1)"


# ---------------------------------------------------------------------------
# P0-1: og:type + article meta tags
# ---------------------------------------------------------------------------

def test_seo_php_emits_og_type_article():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "og:type" in code and "article" in code, \
        "seo.php must emit og:type=article for IPO hubs (P0-1)"


def test_seo_php_emits_article_published_time():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "article:published_time" in code, "seo.php must emit article:published_time (P0-1)"


def test_seo_php_emits_article_modified_time():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "article:modified_time" in code, "seo.php must emit article:modified_time (P0-1)"


def test_seo_php_emits_meta_author():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert 'meta name="author"' in code or "meta name='author'" in code or "'author'" in code, \
        "seo.php must emit <meta name='author'> (P0-1)"


# ---------------------------------------------------------------------------
# P0-2: Person schema in author.php
# ---------------------------------------------------------------------------

def test_author_php_has_person_type():
    with open(AUTHOR_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "Person" in code, "author.php must emit @type Person (P0-2)"


def test_author_php_has_profile_page():
    with open(AUTHOR_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "ProfilePage" in code, "author.php must emit ProfilePage (P0-2)"


def test_author_php_handles_known_slugs():
    with open(AUTHOR_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "admin" in code and "ipo-bulletin" in code, \
        "author.php must handle legacy admin/ipo-bulletin slugs (P0-2)"


def test_author_php_emits_og_type_profile():
    with open(AUTHOR_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "og:type" in code and "profile" in code, \
        "author.php must emit og:type=profile (P0-2)"


# ---------------------------------------------------------------------------
# P1-3: Sitemap lastmod filter
# ---------------------------------------------------------------------------

def test_seo_php_has_lastmod_filter():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "aioseo_sitemap_term" in code, \
        "seo.php must hook aioseo_sitemap_term to inject real lastmod (P1-3)"
    assert "lastmod" in code, "seo.php must set lastmod in sitemap filter (P1-3)"
    assert "1970" not in code or "epoch" not in code.lower(), \
        "seo.php must not hardcode epoch dates"


def test_seo_php_raises_priority_for_open_upcoming():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "0.9" in code and "upcoming" in code, \
        "seo.php must raise sitemap priority to 0.9 for open/upcoming IPOs (P1-3)"


# ---------------------------------------------------------------------------
# P1-4: FinancialProduct schema in seo.php
# ---------------------------------------------------------------------------

def test_seo_php_has_financial_product():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "FinancialProduct" in code, "seo.php must emit FinancialProduct schema (P1-4)"


def test_seo_php_financial_product_has_price():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "lowPrice" in code and "highPrice" in code, \
        "FinancialProduct must expose price range (P1-4)"


def test_seo_php_financial_product_has_lot_size():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "Lot Size" in code, "FinancialProduct must expose lot size (P1-4)"


def test_seo_php_financial_product_has_dates():
    with open(SEO_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "Opening Date" in code and "Closing Date" in code and "Listing Date" in code, \
        "FinancialProduct must expose IPO key dates (P1-4)"


# ---------------------------------------------------------------------------
# PHP syntax check (requires PHP in PATH or at the known path)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not (shutil.which("php") or os.path.exists(PHP_EXE)), reason="PHP not available")
def test_seo_php_syntax():
    php = shutil.which("php") or PHP_EXE
    res = subprocess.run([php, "-l", SEO_PHP], capture_output=True, text=True)
    assert res.returncode == 0, f"PHP syntax error in seo.php: {res.stderr or res.stdout}"


@pytest.mark.skipif(not (shutil.which("php") or os.path.exists(PHP_EXE)), reason="PHP not available")
def test_author_php_syntax():
    php = shutil.which("php") or PHP_EXE
    res = subprocess.run([php, "-l", AUTHOR_PHP], capture_output=True, text=True)
    assert res.returncode == 0, f"PHP syntax error in author.php: {res.stderr or res.stdout}"


# ---------------------------------------------------------------------------
# ipob-schema.php: news posts still have Article/NewsArticle (must NOT regress)
# ---------------------------------------------------------------------------

def test_news_schema_still_uses_article_or_newsarticle():
    """Regression guard: the news-post schema (ipob-schema.php) must not be touched."""
    with open(SCHEMA_PHP, "r", encoding="utf-8") as f:
        code = f.read()
    assert "NewsArticle" in code, "ipob-schema.php NewsArticle must not be removed (regression guard)"
    assert "datePublished" in code, "ipob-schema.php datePublished must not be removed"
    assert "dateModified" in code, "ipob-schema.php dateModified must not be removed"
