print("=== DEBUT DU SCRIPT ===")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time

print("[*] Lancement Chrome...")
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
print("[+] Chrome ouvert !")

driver.get("https://www.tunisietelecom.tn/entreprise/business-solutions/")
print(f"[+] Page chargée : {driver.title}")
print(f"[+] URL : {driver.current_url}")

time.sleep(3)

ids = driver.execute_script(
    "return Array.from(document.querySelectorAll('[id]')).map(e => e.id).filter(Boolean);"
)
print(f"\n=== IDs trouvés ({len(ids)}) ===")
for i in ids:
    print(f"  #{i}")

driver.quit()
print("[+] Terminé.")