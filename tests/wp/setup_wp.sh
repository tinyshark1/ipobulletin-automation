#!/usr/bin/env bash
# Builds a throwaway WordPress with the ipob-hubs and ipob-mail plugins and seeded hub data for tests and screenshots.
# Needs: PHP with mysqli, a MySQL/MariaDB server, WordPress core in $WP_CORE and wp-cli at $WP_CLI.
# Env: WP_DIR WP_CORE WP_CLI DB_HOST DB_NAME DB_USER DB_PASS SITE_URL API_URL
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
wp() { php "$WP_CLI" --path="$WP_DIR" --allow-root "$@"; }

rm -rf "$WP_DIR" && mkdir -p "$WP_DIR" && cp -r "$WP_CORE"/. "$WP_DIR"/
wp config create --dbname="$DB_NAME" --dbuser="$DB_USER" --dbpass="$DB_PASS" --dbhost="$DB_HOST" --skip-check --force
wp config set IPOB_API_URL "$API_URL"
wp config set IPOB_HUBS_CACHE_TTL 1 --raw
wp config set WP_ENVIRONMENT_TYPE local
wp config set DISABLE_WP_CRON true --raw          # the publisher observer is driven by check_publisher.py, not by cron
php -r '[$h,$p]=array_pad(explode(":",getenv("DB_HOST")),2,3306); $m=new mysqli($h,getenv("DB_USER"),getenv("DB_PASS"),"",(int)$p);
  $d=getenv("DB_NAME"); $m->query("DROP DATABASE IF EXISTS `$d`"); $m->query("CREATE DATABASE `$d`") or exit(1);'
wp core install --url="$SITE_URL" --title="IPO Bulletin (test)" --admin_user=admin --admin_password=admin --admin_email=test@example.com --skip-email
wp rewrite structure '/%postname%/' --hard
ln -sfn "$REPO/wp-plugin/ipob-hubs" "$WP_DIR/wp-content/plugins/ipob-hubs"
ln -sfn "$REPO/wp-plugin/ipob-mail" "$WP_DIR/wp-content/plugins/ipob-mail"
ln -sfn "$REPO/wp-plugin/ipob-publisher" "$WP_DIR/wp-content/plugins/ipob-publisher"
mkdir -p "$WP_DIR/wp-content/mu-plugins" && ln -sfn "$REPO/tests/wp/mu/fake-theme-mail.php" "$WP_DIR/wp-content/mu-plugins/fake-theme-mail.php"
ln -sfn "$REPO/tests/wp/mu/fake-ticker.php" "$WP_DIR/wp-content/mu-plugins/fake-ticker.php"
ln -sfn "$REPO/tests/wp/mu/fake-aioseo.php" "$WP_DIR/wp-content/mu-plugins/fake-aioseo.php"
ln -sfn "$REPO/tests/wp/mu/fake-publisher-http.php" "$WP_DIR/wp-content/mu-plugins/fake-publisher-http.php"
wp plugin activate ipob-hubs ipob-mail ipob-publisher
wp user application-password create admin tests --porcelain > "$WP_DIR/.app-password"
wp user create reader reader@example.com --role=subscriber --user_pass=reader >/dev/null
wp user application-password create reader tests --porcelain > "$WP_DIR/.app-password-reader"
wp rewrite flush --hard

term() { wp term create "$1" "$2" --slug="$3" --porcelain; }
ACME=$(term ipob_ipo "Acme Smart Rings IPO" acme-smart-rings-ipo)
wp term meta update "$ACME" isin INE000A01011
wp term meta update "$ACME" board mainboard
wp term meta update "$ACME" status listed
wp term meta update "$ACME" linked_stock_term acmerings
DELTA=$(term ipob_ipo "Delta Foods IPO" delta-foods-ipo)
wp term meta update "$DELTA" board sme
ZETA=$(term ipob_ipo "Zeta Labs IPO" zeta-labs-ipo)
STOCK=$(term ipob_stock "Acme Smart Rings Ltd" acmering)
wp term meta update "$STOCK" nse_symbol ACMERINGS
wp term update ipob_stock "$STOCK" --slug=acmerings            # symbol change: old slug must 301
wp term meta update "$STOCK" sector "Consumer Durables"
NIFTY=$(term ipob_index "Nifty 50" nifty-50)
wp term meta update "$NIFTY" constituents "RELIANCE,ACMERINGS"
wp term meta update "$NIFTY" constituents_as_of 2026-09-30
wp term meta update "$NIFTY" constituents_source "https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv"
BANKNIFTY=$(term ipob_index "Bank Nifty" bank-nifty)
term ipob_index "Sensex" sensex >/dev/null                      # hub with no posts yet: preview must stay hidden

post() {  # title date tax term_id
  local id; id=$(wp post create --post_title="$1" --post_status=publish --post_date="$2" --post_content="Test article." --porcelain)
  wp post term set "$id" "$3" "$4" --by=id >/dev/null; echo "$id"
}
post "Acme Smart Rings IPO: DRHP filed with SEBI" "2026-08-02 09:00:00" ipob_ipo "$ACME" >/dev/null
post "Acme Smart Rings IPO opens: price band set" "2026-09-24 08:00:00" ipob_ipo "$ACME" >/dev/null
L=$(post "Acme Smart Rings shares list at 13% premium" "2026-09-30 10:00:00" ipob_ipo "$ACME")
wp post term add "$L" ipob_stock "$STOCK" --by=id >/dev/null
post "Acme Smart Rings Q2 results preview" "2026-09-30 12:00:00" ipob_stock "$STOCK" >/dev/null
post "Delta Foods SME IPO: issue details" "2026-09-30 09:00:00" ipob_ipo "$DELTA" >/dev/null
post "Zeta Labs files draft papers" "2026-09-28 09:00:00" ipob_ipo "$ZETA" >/dev/null
post "Nifty 50 ends higher on bank gains" "2026-09-29 16:00:00" ipob_index "$NIFTY" >/dev/null
post "Nifty 50 weekly wrap" "2026-09-30 16:00:00" ipob_index "$NIFTY" >/dev/null
post "Bank Nifty slips as lenders weigh on market" "2026-09-30 15:00:00" ipob_index "$BANKNIFTY" >/dev/null
# hub linking (1.2.0): mentions of stock / index hubs in the body, and the "Full IPO details" box
OMEGA=$(term ipob_ipo "Omega Steel IPO" omega-steel-ipo)
OBODY='<h2>Nifty 50 outlook</h2><p>Omega Steel opens its issue as the Nifty 50 and Bank Nifty firm up. Acme Smart Rings shares were flat; the Sensex also rose.</p><p>The Nifty 50 closed higher again. See <a href="https://www.nseindia.com/">NSE</a> and <code>Bank Nifty</code>.</p>'
OID=$(wp post create --post_title="Omega Steel IPO opens today" --post_name=omega-steel-ipo-opens-today --post_status=publish --post_date="2026-09-30 11:00:00" --post_content="$OBODY" --porcelain)
wp post term set "$OID" ipob_ipo "$OMEGA" --by=id >/dev/null
echo "seeded"
