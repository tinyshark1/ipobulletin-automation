path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\wp-theme\ipobulletin-v4\functions.php'
with open(path, 'rb') as f:
    data = f.read()

target = b"""\t$gold_val = ( isset( $indices['GOLD']['value'] ) && '\xe2\x80\x94' !== $indices['GOLD']['value'] && null !== $indices['GOLD']['value'] )
\t\t? number_format( (float) $indices['GOLD']['value'], 2 ) : '\xe2\x80\x94';
\t$gold_pct = ( isset( $indices['GOLD']['change_pct'] ) && null !== $indices['GOLD']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['GOLD']['change_pct'] ) : '';

\t$crude_val = ( isset( $indices['BRENT CRUDE']['value'] ) && '\xe2\x80\x94' !== $indices['BRENT CRUDE']['value'] && null !== $indices['BRENT CRUDE']['value'] )
\t\t? number_format( (float) $indices['BRENT CRUDE']['value'], 2 ) : '\xe2\x80\x94';
\t$crude_pct = ( isset( $indices['BRENT CRUDE']['change_pct'] ) && null !== $indices['BRENT CRUDE']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['BRENT CRUDE']['change_pct'] ) : '';

\t$usdinr_val = ( isset( $indices['USDINR']['value'] ) && '\xe2\x80\x94' !== $indices['USDINR']['value'] && null !== $indices['USDINR']['value'] )
\t\t? number_format( (float) $indices['USDINR']['value'], 2 ) : '\xe2\x80\x94';""".replace(b'\n', b'\r\n')

replacement = b"""\t$gold_val = ( isset( $indices['GOLD']['value'] ) && '\xe2\x80\x94' !== $indices['GOLD']['value'] && null !== $indices['GOLD']['value'] )
\t\t? number_format( (float) $indices['GOLD']['value'], 2 ) : '\xe2\x80\x94';
\t// FX and Commodities: When previousClose equals price (or 0.00% change), show '\xe2\x80\x94' per Claude ORDERS_2026-10-22_2000_REVIEW2
\t$gold_pct_raw  = $indices['GOLD']['change_pct'] ?? null;
\t$gold_pct      = ( null !== $gold_pct_raw && '\xe2\x80\x94' !== $gold_pct_raw && 0.0 !== (float) $gold_pct_raw )
\t\t? sprintf( '%+.2f%%', (float) $gold_pct_raw ) : ( ( null !== $gold_pct_raw && '\xe2\x80\x94' !== $gold_pct_raw ) ? '\xe2\x80\x94' : '' );

\t$crude_val = ( isset( $indices['BRENT CRUDE']['value'] ) && '\xe2\x80\x94' !== $indices['BRENT CRUDE']['value'] && null !== $indices['BRENT CRUDE']['value'] )
\t\t? number_format( (float) $indices['BRENT CRUDE']['value'], 2 ) : '\xe2\x80\x94';
\t$crude_pct_raw = $indices['BRENT CRUDE']['change_pct'] ?? null;
\t$crude_pct     = ( null !== $crude_pct_raw && '\xe2\x80\x94' !== $crude_pct_raw && 0.0 !== (float) $crude_pct_raw )
\t\t? sprintf( '%+.2f%%', (float) $crude_pct_raw ) : ( ( null !== $crude_pct_raw && '\xe2\x80\x94' !== $crude_pct_raw ) ? '\xe2\x80\x94' : '' );

\t$usdinr_val     = ( isset( $indices['USDINR']['value'] ) && '\xe2\x80\x94' !== $indices['USDINR']['value'] && null !== $indices['USDINR']['value'] )
\t\t? number_format( (float) $indices['USDINR']['value'], 2 ) : '\xe2\x80\x94';
\t$usdinr_pct_raw = $indices['USDINR']['change_pct'] ?? null;
\t$usdinr_pct     = ( null !== $usdinr_pct_raw && '\xe2\x80\x94' !== $usdinr_pct_raw && 0.0 !== (float) $usdinr_pct_raw )
\t\t? sprintf( '%+.2f%%', (float) $usdinr_pct_raw ) : ( ( null !== $usdinr_pct_raw && '\xe2\x80\x94' !== $usdinr_pct_raw ) ? '\xe2\x80\x94' : '' );""".replace(b'\n', b'\r\n')

if target in data:
    data = data.replace(target, replacement, 1)
    old_item = b"'usdinr'           => $usdinr_val,"
    new_item = b"'usdinr'           => $usdinr_val,\r\n\t\t'usdinr_chg'       => $usdinr_pct,"
    data = data.replace(old_item, new_item, 1)
    with open(path, 'wb') as f:
        f.write(data)
    print('Replaced successfully!')
else:
    print('Target not found!')
