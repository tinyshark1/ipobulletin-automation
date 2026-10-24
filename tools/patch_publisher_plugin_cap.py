"""Update default daily cap from 15 to 10 in ipob-publisher plugin files."""
from pathlib import Path

plugin_file = Path("wp-plugin/ipob-publisher/ipob-publisher.php")
text = plugin_file.read_text(encoding="utf-8")
text = text.replace("get_option( 'ipob_publisher_daily_cap', 15 )", "get_option( 'ipob_publisher_daily_cap', 10 )")
text = text.replace("Default: 15", "Default: 10")
text = text.replace("15-post daily schedule", "10-post daily schedule")
text = text.replace("15-post publishing engine", "10-post publishing engine")
plugin_file.write_text(text, encoding="utf-8")
print("Updated wp-plugin/ipob-publisher/ipob-publisher.php")

guar_file = Path("wp-plugin/ipob-publisher/includes/guarantee.php")
text2 = guar_file.read_text(encoding="utf-8")
text2 = text2.replace("get_option( 'ipob_publisher_daily_cap', 15 )", "get_option( 'ipob_publisher_daily_cap', 10 )")
guar_file.write_text(text2, encoding="utf-8")
print("Updated wp-plugin/ipob-publisher/includes/guarantee.php")
