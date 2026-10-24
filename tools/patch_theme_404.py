import re

path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\wp-theme\ipobulletin-v4\functions.php'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = """\t$gold_val = ( isset( $indices['GOLD']['value'] ) && '—' !== $indices['GOLD']['value'] && null !== $indices['GOLD']['value'] )
\t\t? number_format( (float) $indices['GOLD']['value'], 2 ) : '—';
\t$gold_pct = ( isset( $indices['GOLD']['change_pct'] ) && null !== $indices['GOLD']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['GOLD']['change_pct'] ) : '';

\t$crude_val = ( isset( $indices['BRENT CRUDE']['value'] ) && '—' !== $indices['BRENT CRUDE']['value'] && null !== $indices['BRENT CRUDE']['value'] )
\t\t? number_format( (float) $indices['BRENT CRUDE']['value'], 2 ) : '—';
\t$crude_pct = ( isset( $indices['BRENT CRUDE']['change_pct'] ) && null !== $indices['BRENT CRUDE']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['BRENT CRUDE']['change_pct'] ) : '';

\t$usdinr_val = ( isset( $indices['USDINR']['value'] ) && '—' !== $indices['USDINR']['value'] && null !== $indices['USDINR']['value'] )
\t\t? number_format( (float) $indices['USDINR']['value'], 2 ) : '—';"""

replacement = """\t$gold_val = ( isset( $indices['GOLD']['value'] ) && '—' !== $indices['GOLD']['value'] && null !== $indices['GOLD']['value'] )
\t\t? number_format( (float) $indices['GOLD']['value'], 2 ) : '—';
\t// FX and Commodities: When previousClose equals price (or 0.00% change), show '—' per Claude ORDERS_2026-10-22_2000_REVIEW2
\t$gold_pct_raw  = $indices['GOLD']['change_pct'] ?? null;
\t$gold_pct      = ( null !== $gold_pct_raw && '—' !== $gold_pct_raw && 0.0 !== (float) $gold_pct_raw )
\t\t? sprintf( '%+.2f%%', (float) $gold_pct_raw ) : ( ( null !== $gold_pct_raw && '—' !== $gold_pct_raw ) ? '—' : '' );

\t$crude_val = ( isset( $indices['BRENT CRUDE']['value'] ) && '—' !== $indices['BRENT CRUDE']['value'] && null !== $indices['BRENT CRUDE']['value'] )
\t\t? number_format( (float) $indices['BRENT CRUDE']['value'], 2 ) : '—';
\t$crude_pct_raw = $indices['BRENT CRUDE']['change_pct'] ?? null;
\t$crude_pct     = ( null !== $crude_pct_raw && '—' !== $crude_pct_raw && 0.0 !== (float) $crude_pct_raw )
\t\t? sprintf( '%+.2f%%', (float) $crude_pct_raw ) : ( ( null !== $crude_pct_raw && '—' !== $crude_pct_raw ) ? '—' : '' );

\t$usdinr_val     = ( isset( $indices['USDINR']['value'] ) && '—' !== $indices['USDINR']['value'] && null !== $indices['USDINR']['value'] )
\t\t? number_format( (float) $indices['USDINR']['value'], 2 ) : '—';
\t$usdinr_pct_raw = $indices['USDINR']['change_pct'] ?? null;
\t$usdinr_pct     = ( null !== $usdinr_pct_raw && '—' !== $usdinr_pct_raw && 0.0 !== (float) $usdinr_pct_raw )
\t\t? sprintf( '%+.2f%%', (float) $usdinr_pct_raw ) : ( ( null !== $usdinr_pct_raw && '—' !== $usdinr_pct_raw ) ? '—' : '' );"""

# Normalize CRLF for matching
content_normalized = content.replace('\r\n', '\n')
target_normalized = target.replace('\r\n', '\n')
replacement_normalized = replacement.replace('\r\n', '\n')

if target_normalized in content_normalized:
    content_normalized = content_normalized.replace(target_normalized, replacement_normalized, 1)
    # Also add 'usdinr_chg' to array
    old_array = "'usdinr'           => $usdinr_val,"
    new_array = "'usdinr'           => $usdinr_val,\n\t\t'usdinr_chg'       => $usdinr_pct,"
    content_normalized = content_normalized.replace(old_array, new_array, 1)
    
    # Save back with original line endings
    with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(content_normalized.replace('\n', '\r\n'))
    print("functions.php updated successfully!")
else:
    print("Target NOT found in functions.php")
