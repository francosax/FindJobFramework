# FindJobFramework/setup_credentials.py
# Esegui questo script UNA SOLA VOLTA per configurare le tue credenziali in modo sicuro.
import configparser
import getpass
import sys

def setup_credentials():
    """
    Chiede all'utente email e password e le salva in un file config.ini.
    """
    print("--- Configurazione Sicura delle Credenziali di LinkedIn ---")
    print("Le tue credenziali verranno salvate nel file 'config.ini'.")
    print("Assicurati di non condividere mai questo file.")

    email = input("Inserisci la tua email di LinkedIn: ")

    # --- CORREZIONE QUI ---
    # Sostituito getpass con input() per massima compatibilità con gli IDE.
    # NOTA: La password sarà visibile durante l'inserimento.
    try:
        password = input("Inserisci la tua password di LinkedIn: ")
    except (EOFError, KeyboardInterrupt):
        # Gestisce il caso in cui l'utente interrompa l'input
        print("\n\nConfigurazione annullata.")
        sys.exit(0)


    if not email or not password:
        print("\nErrore: Email e password non possono essere vuoti.")
        return

    config = configparser.ConfigParser()
    config['linkedin'] = {
        'email': email,
        'password': password
    }

    try:
        with open('config.ini', 'w') as configfile:
            config.write(configfile)
        print("\nSuccesso! Le tue credenziali sono state salvate in 'config.ini'.")
        print("Ora puoi eseguire lo scraper con 'python run_scraper.py'.")
    except IOError as e:
        print(f"\nErrore durante il salvataggio del file di configurazione: {e}")

if __name__ == "__main__":
    setup_credentials()

