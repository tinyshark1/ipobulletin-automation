path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\scratch\wordpress\wp-config.php'
with open(path, 'r', encoding='utf-8') as f:
    c = f.read()

c = c.replace("define( 'IPOB_API_URL', 'http://127.0.0.1:8090' );", "define( 'IPOB_API_URL', 'https://api.ipobulletin.com' );")

with open(path, 'w', encoding='utf-8') as f:
    f.write(c)

print("Updated wp-config.php successfully")
